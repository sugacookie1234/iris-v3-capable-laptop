"""School sites through the IRIS browser: allowlist, sign-in hand-off, read-only, page readers."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from zoneinfo import ZoneInfo

from iris import school
from iris.school import guard, pages
from iris.school.browser import JS_HTML, JS_STATE, NeedsSignIn, SchoolBrowser, SchoolError, _Session

FIXTURES = Path(__file__).parent / "fixtures" / "school"


def fixture(name):
    # A key-shaped placeholder is built here, so no key-like text is ever committed.
    key = "-".join(("sk", "or", "v1", "0123456789abcdef" * 4))
    return (FIXTURES / name).read_text(encoding="utf-8").replace("{{SYNTHETIC_KEY}}", key)


class GuardTests(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(guard.classify("https://moodle.concordia.ca/moodle/my/"), "app")
        self.assertEqual(guard.classify("https://outlook.office.com/mail/inbox"), "app")
        self.assertEqual(guard.classify("https://login.microsoftonline.com/common/oauth2"), "sign_in")
        self.assertEqual(guard.classify("https://moodle.concordia.ca/moodle/login/index.php"), "sign_in")
        self.assertEqual(guard.classify("https://outlook.office.com/mail/", "Approve sign in request"), "sign_in")
        self.assertEqual(guard.classify("https://evil.test/phish"), "blocked")
        self.assertEqual(guard.classify("https://moodle.concordia.ca.evil.test/"), "blocked")  # suffix trick
        self.assertEqual(guard.classify("http://moodle.concordia.ca/"), "blocked")             # not HTTPS
        self.assertEqual(guard.classify("about:blank"), "blocked")
        self.assertEqual(guard.classify("https://lib.concordia.ca/", settings={"IRIS_SCHOOL_DOMAINS": "lib.concordia.ca"}), "app")


class PageTests(unittest.TestCase):
    def test_moodle_deadlines(self):
        items = pages.moodle_upcoming(fixture("moodle_upcoming.html"), year=2026)
        self.assertEqual([(i["title"], i["due_local"]) for i in items],
                         [("Assignment 3: Recursion", "2026-12-25T23:59"), ("Quiz 4 closes", "2027-01-04T09:00")])
        self.assertEqual(items[0]["course"], "COMP 248 - Object-Oriented Programming I")

    def test_outlook_inbox_marks_unread_and_keeps_text_as_data(self):
        messages = pages.outlook_inbox(fixture("outlook_inbox.html"))
        self.assertEqual([(m["from"], m["unread"]) for m in messages], [("Dr Lee", True), ("Student Services", False)])
        cleaned = school._clean(messages)
        self.assertNotIn("0123456789abcdef" * 4, json.dumps(cleaned))          # secrets never leave this module

    def test_student_centre(self):
        classes = pages.student_schedule(fixture("schedule.html"))
        self.assertEqual([(c["course"][:8], c["days_times"]) for c in classes],
                         [("COMP 248", "TuTh 10:15AM - 11:30AM"), ("MATH 205", "MoWe 1:15PM - 2:30PM")])
        grades = pages.student_grades(fixture("grades.html"))
        self.assertEqual([(g["course"], g["grade"]) for g in grades], [("COMP 248", "A-"), ("ENGL 212", "B+")])

    def test_unknown_markup_gives_nothing_rather_than_guesses(self):
        for reader in (lambda h: pages.moodle_upcoming(h, year=2026), pages.outlook_inbox,
                       pages.student_schedule, pages.student_grades):
            self.assertEqual(reader("<html><body><p>Something else entirely</p></body></html>"), [])


class FakeSession:
    """Plays a sequence of page states; records every DevTools call."""

    def __init__(self, states, html="<html></html>", ready=True):
        self.states, self.html, self.ready, self.calls, self.closed = list(states), html, ready, [], False

    def call(self, method, params=None, timeout=30.0):
        self.calls.append(method)
        return {"windowId": 1} if method == "Browser.getWindowForTarget" else {}

    def evaluate(self, script):
        if script == JS_STATE:
            url, text = self.states.pop(0) if len(self.states) > 1 else self.states[0]
            return json.dumps({"u": url, "r": "complete", "t": text})
        if script == JS_HTML:
            return self.html
        return self.ready

    def close(self):
        self.closed = True


class BrowserTests(unittest.TestCase):
    def browser(self, session):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        clock = iter(range(0, 10_000))
        browser = SchoolBrowser({"IRIS_SCHOOL_PROFILE": self.tmp.name}, launch=lambda url: None,
                                session_factory=lambda endpoint: session, sleep=lambda s: None,
                                clock=lambda: next(clock))
        browser._endpoint = lambda: "ws://127.0.0.1:9/devtools/page/x"
        browser._close_browser = lambda s: s.calls.append("CLOSED")
        return browser

    def test_an_allowed_page_is_read_and_the_browser_closed(self):
        session = FakeSession([("https://moodle.concordia.ca/moodle/calendar/view.php", "Upcoming events")],
                              html=fixture("moodle_upcoming.html"))
        page = self.browser(session).read("moodle")
        self.assertIn("Assignment 3", page.html)
        self.assertIn("CLOSED", session.calls)
        self.assertFalse({"Input.dispatchKeyEvent", "Input.dispatchMouseEvent", "Input.insertText"} & set(session.calls))

    def test_sign_in_is_left_to_the_owner_with_the_window_open(self):
        session = FakeSession([("https://login.microsoftonline.com/common/login", "Approve sign in request")])
        with self.assertRaises(NeedsSignIn) as caught:
            self.browser(session).read("outlook")
        self.assertIn("Authenticator", str(caught.exception))
        self.assertIn("Browser.setWindowBounds", session.calls)   # shown to the owner
        self.assertNotIn("CLOSED", session.calls)                  # kept open for the sign-in
        self.assertFalse({"Input.dispatchKeyEvent", "Input.insertText"} & set(session.calls))

    def test_an_unexpected_page_ends_the_session(self):
        session = FakeSession([("https://evil.test/collect", "Enter your bank details")])
        with self.assertRaises(SchoolError) as caught:
            self.browser(session).read("moodle")
        self.assertIn("evil.test", str(caught.exception))
        self.assertIn("CLOSED", session.calls)
        self.assertGreaterEqual(session.calls.count("Page.navigate"), 2)  # then blanked

    def test_a_page_that_never_loads_times_out(self):
        session = FakeSession([("https://outlook.office.com/mail/inbox", "Loading")], ready=False)
        with self.assertRaises(SchoolError):
            self.browser(session).read("outlook")

    def test_lockdown_stops_the_browser_before_it_starts(self):
        from iris.security.guard import LockdownActive
        with mock.patch("iris.security.guard.ensure_not_locked", side_effect=LockdownActive("IRIS is locked down.")):
            with self.assertRaises(SchoolError):
                self.browser(FakeSession([("https://moodle.concordia.ca/", "")])).read("moodle")

    def test_only_fixed_read_only_scripts_may_run(self):
        session = _Session.__new__(_Session)
        with self.assertRaises(SchoolError):
            session.evaluate("document.forms[0].submit()")


class RegistrationTests(unittest.TestCase):
    """School tools exist only when the owner turned them on, and never for MCP clients."""

    def settings(self, folder, **extra):
        return {"IRIS_MODEL": "unused", "IRIS_PROVIDER_URL": "http://127.0.0.1:9",
                "IRIS_TASKS_PATH": str(Path(folder) / "t.sqlite3"), "IRIS_GOALS_PATH": str(Path(folder) / "g.sqlite3"),
                "IRIS_MEMORY_PATH": str(Path(folder) / "m.sqlite3"), **extra}

    def names(self, settings, folder):
        from iris.terminal import create_brain, load_config
        brain = create_brain(load_config(settings), memory_path=Path(folder) / "m.sqlite3")
        return {spec.name for spec in brain._tool_executor.specifications()}

    def test_off_unless_turned_on_and_follows_the_given_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertFalse({n for n in self.names(self.settings(folder), folder) if n.startswith("school_")})
            on = self.names(self.settings(folder, IRIS_SCHOOL_BROWSER="true"), folder)
            self.assertIn("school_outlook_inbox", on)
            off = self.names(self.settings(folder, IRIS_SCHOOL_BROWSER="false"), folder)
            self.assertFalse({n for n in off if n.startswith("school_")})

    def test_never_offered_through_the_mcp_tools_server(self):
        from iris.mcp_server import IrisTools
        with tempfile.TemporaryDirectory() as folder:
            tools = IrisTools(Path(folder), self.settings(folder, IRIS_SCHOOL_BROWSER="true"))
            self.assertFalse([n for n in tools.specs if n.startswith("school_")])


class MoodleCacheTests(unittest.TestCase):
    def test_recent_moodle_reads_feed_the_brief_and_old_ones_do_not(self):
        zone = ZoneInfo("America/New_York")
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            school.save_moodle([{"title": "Assignment 3", "due_local": "2026-12-25T23:59"},
                                {"title": "Far away", "due_local": "2027-03-01T09:00"}], cache,
                               read_at=datetime(2026, 12, 25, 8, tzinfo=zone))
            now = datetime(2026, 12, 25, 9, tzinfo=zone).astimezone(timezone.utc)
            found = school.moodle_deadlines(zone, now, cache)
            self.assertEqual([(d["title"], d["status"]) for d in found], [("Assignment 3 (Moodle)", "due_today")])
            self.assertEqual(school.moodle_deadlines(zone, now + timedelta(days=3), cache), [])

    def test_school_words(self):
        for text in ("Anything new on Moodle?", "check my school email", "What are my grades?", "my class schedule"):
            self.assertTrue(school.is_school_request(text), text)
        self.assertFalse(school.is_school_request("Good morning"))


if __name__ == "__main__":
    unittest.main()
