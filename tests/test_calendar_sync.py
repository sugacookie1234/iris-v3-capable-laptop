"""Private iCal link sync: slimmed local copy readable by the existing calendar tool."""
from datetime import date, datetime
import io
from pathlib import Path
import tempfile
import unittest
from zoneinfo import ZoneInfo

from iris.calendar import CalendarSource, list_events
import urllib.error

from iris.calendar_sync import (CalendarSyncError, CalendarSyncer, FILE_NAME, MAX_LOCAL, configured_links,
                                configured_url, main, setting_name, slim, sync)
from iris.terminal import load_config

TODAY = date(2026, 12, 20)
LINK = "https://calendar.google.com/calendar/ical/synthetic%40example.com/private-0123456789abcdef/basic.ics"

FEED = """BEGIN:VCALENDAR\r
PRODID:-//Google Inc//Google Calendar 70.9054//EN\r
VERSION:2.0\r
CALSCALE:GREGORIAN\r
X-WR-CALNAME:Synthetic\r
X-WR-TIMEZONE:America/Toronto\r
BEGIN:VTIMEZONE\r
TZID:America/Toronto\r
BEGIN:STANDARD\r
TZOFFSETFROM:-0400\r
TZOFFSETTO:-0500\r
TZNAME:EST\r
DTSTART:19701101T020000\r
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU\r
END:STANDARD\r
END:VTIMEZONE\r
BEGIN:VEVENT\r
DTSTART;TZID=America/Toronto:20261221T140000\r
DTEND;TZID=America/Toronto:20261221T150000\r
UID:upcoming@synthetic\r
SUMMARY:Supplier call with Northwind\r
DESCRIPTION:Join https://zoom.example/j/123?pwd=SyntheticPasscode123 meeting\r
 continues on a folded line\r
ATTENDEE;CN=Someone:mailto:someone@example.com\r
LOCATION:Online\r
BEGIN:VALARM\r
ACTION:DISPLAY\r
TRIGGER:-PT10M\r
END:VALARM\r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;VALUE=DATE:20230105\r
UID:old@synthetic\r
SUMMARY:Ancient event\r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;TZID=America/Toronto:20250106T090000\r
DTEND;TZID=America/Toronto:20250106T100000\r
RRULE:FREQ=WEEKLY;BYDAY=MO\r
UID:weekly@synthetic\r
SUMMARY:Weekly COMP 248 lecture\r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;VALUE=DATE:20290101\r
UID:far@synthetic\r
SUMMARY:Far future\r
END:VEVENT\r
END:VCALENDAR\r
"""


class FakeOpener:
    def __init__(self, body=FEED.encode(), error=None):
        self.body, self.error, self.requests = body, error, []

    def open(self, request, timeout):
        self.requests.append(request)
        if self.error:
            raise self.error
        return io.BytesIO(self.body)


class SlimTests(unittest.TestCase):
    def test_keeps_window_and_recurring_drops_private_details(self):
        text, counts = slim(FEED, today=TODAY)
        self.assertEqual((counts["events_in_feed"], counts["events_kept"]), (4, 2))
        self.assertIn("Supplier call with Northwind", text)
        self.assertIn("Weekly COMP 248 lecture", text)
        for gone in ("Ancient event", "Far future", "pwd=", "mailto:", "VALARM", "DESCRIPTION", "X-WR-CALNAME"):
            self.assertNotIn(gone, text)
        self.assertIn("BEGIN:VTIMEZONE", text)

    def test_series_that_ended_before_the_window_is_dropped(self):
        ended = ("BEGIN:VEVENT\r\nDTSTART:20250106T140000Z\r\nRRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20250501T000000Z\r\n"
                 "UID:ended@synthetic\r\nSUMMARY:Last year's class\r\nEND:VEVENT\r\n")
        text, counts = slim(FEED.replace("END:VCALENDAR", ended + "END:VCALENDAR"), today=TODAY)
        self.assertNotIn("Last year's class", text)
        self.assertIn("Weekly COMP 248 lecture", text)  # open-ended series stays
        self.assertEqual(counts["events_kept"], 2)

    def test_large_feed_is_trimmed_to_fit_nearest_first(self):
        events = "".join(
            f"BEGIN:VEVENT\r\nDTSTART;VALUE=DATE:2027{(i % 12) + 1:02}{(i % 27) + 1:02}\r\nUID:e{i}\r\n"
            f"SUMMARY:Event {i} {'x' * 200}\r\nEND:VEVENT\r\n" for i in range(600))
        text, counts = slim("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n" + events + "END:VCALENDAR\r\n", today=TODAY)
        self.assertLessEqual(len(text.encode()), MAX_LOCAL)
        self.assertGreater(counts["dropped_for_size"], 0)


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_synced_copy_is_readable_by_the_calendar_tool(self):
        sync(LINK, self.tmp.name, opener=FakeOpener(), today=TODAY)
        source = CalendarSource(self.tmp.name, FILE_NAME, "America/Toronto")
        listed = list_events(source, "upcoming", 7, at=datetime(2026, 12, 20, 12, tzinfo=ZoneInfo("America/Toronto")))
        events = {event["title"]: event for event in listed["events"]}
        self.assertEqual(events["Supplier call with Northwind"]["start_local"], "2026-12-21T14:00:00-05:00")
        self.assertEqual(events["Weekly COMP 248 lecture"]["start_local"], "2026-12-21T09:00:00-05:00")

    def test_webcal_links_become_https(self):
        opener = FakeOpener()
        sync("webcal://p01-caldav.icloud.com/published/2/synthetic", self.tmp.name, opener=opener, today=TODAY)
        self.assertTrue(opener.requests[0].full_url.startswith("https://"))

    def test_rejects_insecure_or_non_calendar_and_never_echoes_the_link(self):
        for link, opener in (("http://calendar.example/basic.ics", FakeOpener()),
                             (LINK, FakeOpener(body=b"<html>sign in</html>"))):
            with self.subTest(link=link), self.assertRaises(CalendarSyncError) as caught:
                sync(link, self.tmp.name, opener=opener, today=TODAY)
            self.assertNotIn("private-0123456789abcdef", str(caught.exception))
        self.assertFalse((Path(self.tmp.name) / FILE_NAME).exists())

    def test_background_failure_is_a_status_without_the_link(self):
        syncer = CalendarSyncer(LINK, self.tmp.name)
        import urllib.error
        from unittest.mock import patch
        with patch("iris.calendar_sync.download", side_effect=CalendarSyncError("The calendar host could not be reached.")):
            status = syncer.sync_now()
        self.assertEqual(status["state"], "error")
        self.assertNotIn("private", status["message"])


SECOND = """BEGIN:VCALENDAR\r
VERSION:2.0\r
X-WR-TIMEZONE:Asia/Ho_Chi_Minh\r
BEGIN:VTIMEZONE\r
TZID:America/Toronto\r
BEGIN:STANDARD\r
DTSTART:19701101T020000\r
TZOFFSETFROM:-0400\r
TZOFFSETTO:-0500\r
END:STANDARD\r
END:VTIMEZONE\r
BEGIN:VEVENT\r
DTSTART;TZID=America/Toronto:20261221T230000\r
DTEND;TZID=America/Toronto:20261222T063000\r
RRULE:FREQ=WEEKLY;BYDAY=SU,MO;WKST=SU\r
UID:sleep@synthetic-routines\r
SUMMARY:Sleep\r
END:VEVENT\r
END:VCALENDAR\r
"""
LINK_2 = "https://calendar.google.com/calendar/ical/routines%40example.com/private-fedcba9876543210/basic.ics"


class SequenceOpener:
    """Answers each request with the next body (or raises the next error)."""

    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []

    def open(self, request, timeout):
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(answer)


class MultipleCalendarTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_two_calendars_are_merged_into_one_readable_copy(self):
        counts = sync([LINK, LINK_2], self.tmp.name, opener=SequenceOpener(FEED.encode(), SECOND.encode()), today=TODAY)
        self.assertEqual((counts["calendars"], counts["events_in_feed"]), (2, 5))
        text = (Path(self.tmp.name) / FILE_NAME).read_text(encoding="utf-8")
        self.assertEqual(text.count("TZID:America/Toronto"), 1, "a shared time zone is written once")
        self.assertEqual(text.count("X-WR-TIMEZONE"), 1, "the first calendar's header wins")
        source = CalendarSource(self.tmp.name, FILE_NAME, "America/Toronto")
        listed = list_events(source, "tomorrow", at=datetime(2026, 12, 20, 12, tzinfo=ZoneInfo("America/Toronto")))
        self.assertEqual(sorted(e["title"] for e in listed["events"]),
                         ["Sleep", "Supplier call with Northwind", "Weekly COMP 248 lecture"])

    def test_a_failing_calendar_keeps_the_previous_copy_and_hides_links(self):
        sync(LINK, self.tmp.name, opener=FakeOpener(), today=TODAY)
        before = (Path(self.tmp.name) / FILE_NAME).read_bytes()
        failing = SequenceOpener(FEED.encode(), urllib.error.URLError("down"))
        with self.assertRaises(CalendarSyncError) as caught:
            sync([LINK, LINK_2], self.tmp.name, opener=failing, today=TODAY)
        self.assertTrue(str(caught.exception).startswith("Calendar 2:"))
        for secret in ("private-0123456789abcdef", "private-fedcba9876543210"):
            self.assertNotIn(secret, str(caught.exception))
        self.assertEqual((Path(self.tmp.name) / FILE_NAME).read_bytes(), before)

    def test_settings_for_numbered_calendars(self):
        self.assertEqual(setting_name(1), "IRIS_CALENDAR_ICS_URL")
        self.assertEqual(setting_name(2), "IRIS_CALENDAR_ICS_URL_2")
        with self.assertRaises(ValueError):
            setting_name(6)
        env = {"IRIS_CALENDAR_ICS_URL": " ", "IRIS_CALENDAR_ICS_URL_2": LINK_2, "IRIS_CALENDAR_ICS_URL_3": LINK}
        self.assertEqual(configured_links(env), {2: LINK_2, 3: LINK})
        self.assertEqual(configured_url(env), LINK_2)

    def test_only_a_second_calendar_still_makes_the_synced_copy_the_calendar(self):
        config = load_config({"IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_MODEL": "m",
                              "IRIS_CALENDAR_ICS_URL_2": LINK_2})
        self.assertEqual(config.calendar_path, FILE_NAME)

    def test_list_shows_numbers_never_links(self):
        from contextlib import redirect_stdout
        from unittest.mock import patch
        output = io.StringIO()
        with patch("iris.local_config.effective_environment",
                   return_value={"IRIS_CALENDAR_ICS_URL": LINK, "IRIS_CALENDAR_ICS_URL_2": LINK_2}), \
                redirect_stdout(output):
            self.assertEqual(main(["--list"]), 0)
        self.assertIn("1, 2", output.getvalue())
        self.assertNotIn("private-", output.getvalue())

    def test_out_of_range_number_is_refused_before_anything_is_saved(self):
        from contextlib import redirect_stdout
        from unittest.mock import patch
        with patch("iris.local_config.save_updates") as save, redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--set-link", "9"]), 1)
        save.assert_not_called()


class CalendarPeriodTests(unittest.TestCase):
    """'Tomorrow' and specific days were not expressible: days=1 means today only."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        sync(LINK, self.tmp.name, opener=FakeOpener(), today=TODAY)
        self.source = CalendarSource(self.tmp.name, FILE_NAME, "America/Toronto")
        self.at = datetime(2026, 12, 20, 8, 30, tzinfo=ZoneInfo("America/Toronto"))  # Sunday morning

    def titles(self, **kwargs):
        return sorted(e["title"] for e in list_events(self.source, at=self.at, **kwargs)["events"])

    def test_tomorrow(self):
        self.assertEqual(self.titles(period="tomorrow"), ["Supplier call with Northwind", "Weekly COMP 248 lecture"])
        self.assertEqual(self.titles(period="today"), [])

    def test_specific_date(self):
        self.assertEqual(self.titles(date="2026-12-28"), ["Weekly COMP 248 lecture"])
        with self.assertRaises(ValueError):
            self.titles(date="28/12/2026")

    def test_duration_events_no_longer_break_the_calendar(self):
        path = Path(self.tmp.name) / "duration.ics"
        path.write_bytes(b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:d@s\r\n"
                         b"DTSTART:20261221T150000Z\r\nDURATION:PT1H30M\r\nSUMMARY:Dentist\r\nEND:VEVENT\r\n"
                         b"END:VCALENDAR\r\n")
        events = list_events(CalendarSource(self.tmp.name, "duration.ics", "America/Toronto"),
                             period="tomorrow", at=self.at)["events"]
        self.assertEqual((events[0]["title"], events[0]["end_local"]), ("Dentist", "2026-12-21T11:30:00-05:00"))

    def test_doubled_carriage_returns_are_line_breaks(self):
        path = Path(self.tmp.name) / "crcr.ics"
        path.write_bytes(b"BEGIN:VCALENDAR\r\r\nVERSION:2.0\r\r\nBEGIN:VEVENT\r\r\nUID:c@s\r\r\n"
                         b"DTSTART:20261221T150000Z\r\r\nDTEND:20261221T160000Z\r\r\nSUMMARY:Gym\r\r\n"
                         b"END:VEVENT\r\r\nEND:VCALENDAR\r\r\n")
        events = list_events(CalendarSource(self.tmp.name, "crcr.ics", "America/Toronto"),
                             period="tomorrow", at=self.at)["events"]
        self.assertEqual([e["title"] for e in events], ["Gym"])


class ConfigTests(unittest.TestCase):
    def test_link_makes_the_synced_copy_the_calendar(self):
        base = {"IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_MODEL": "m"}
        self.assertIsNone(load_config(base).calendar_path)
        config = load_config(dict(base, IRIS_CALENDAR_ICS_URL=LINK))
        self.assertEqual(config.calendar_path, FILE_NAME)
        self.assertTrue(config.calendar_root.replace("\\", "/").endswith(".local/calendar"))
        self.assertEqual(configured_url({"IRIS_CALENDAR_ICS_URL": "  "}), None)

    def test_explicit_calendar_file_wins(self):
        config = load_config({"IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_MODEL": "m",
                              "IRIS_CALENDAR_ICS_URL": LINK, "IRIS_CALENDAR_PATH": "mine.ics",
                              "IRIS_CALENDAR_ROOT": "D:/somewhere"})
        self.assertEqual((config.calendar_path, config.calendar_root), ("mine.ics", "D:/somewhere"))


if __name__ == "__main__":
    unittest.main()
