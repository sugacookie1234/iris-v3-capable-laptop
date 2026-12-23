"""Proactive calendar: heads-ups, clashes across merged calendars, and the daily brief."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from zoneinfo import ZoneInfo

from iris import agenda
from iris.calendar import CalendarSource
from iris.desktop.reminder_service import ReminderService

ZONE = ZoneInfo("America/New_York")
DAY = datetime(2026, 12, 22, tzinfo=ZONE)


def at(hour, minute=0, day=0):
    return (DAY + timedelta(days=day, hours=hour, minutes=minute)).astimezone(timezone.utc)


def event(title, start, end, uid=None, all_day=False):
    return {"uid": uid or title, "title": title, "location": "", "all_day": all_day,
            "start": start.isoformat(), "end": end.isoformat(),
            "start_local": start.astimezone(ZONE).isoformat(), "end_local": end.astimezone(ZONE).isoformat()}


def ics(*events):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0"]
    for uid, title, start, end in events:
        lines += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTART;TZID=America/New_York:{start:%Y%m%dT%H%M%S}",
                  f"DTEND;TZID=America/New_York:{end:%Y%m%dT%H%M%S}", f"SUMMARY:{title}", "END:VEVENT"]
    return "\r\n".join(lines + ["END:VCALENDAR", ""])


class AgendaTests(unittest.TestCase):
    def test_overlaps_are_clashes_but_duplicates_and_all_day_are_not(self):
        lab = event("Physics lab", at(14), at(16), "a")
        shift = event("Shift at work", at(15), at(19), "b")
        copy = event("Physics lab", at(14), at(16), "a-copy-from-calendar-2")
        holiday = event("Holidays", at(0), at(0, day=1), "h", all_day=True)
        after = event("Gym", at(19), at(20), "g")  # touching, not overlapping
        pairs = agenda.clashes([lab, shift, copy, holiday, after])
        self.assertEqual([(a["title"], b["title"]) for a, b in pairs], [("Physics lab", "Shift at work")])

    def test_heads_up_message(self):
        lab = event("Physics lab", at(14), at(16))
        shift = event("Shift at work", at(15), at(19))
        text = agenda.event_message(lab, [shift], ZONE, at(13, 50))
        self.assertEqual(text, "Heads-up, sir: Physics lab starts in 10 minutes, at 14:00. It overlaps Shift at work (15:00).")

    def test_brief_states_facts_then_one_suggestion(self):
        today = [event("COMP 248 lecture", at(9), at(10)), event("Physics lab", at(14), at(16))]
        deadlines = [{"title": "Lab report", "status": "due_today", "due_at": at(17).isoformat()},
                     {"title": "Pay internet bill", "status": "overdue", "due_at": at(0, day=-1).isoformat()}]
        pairs = [(event("Physics lab", at(14, day=1), at(16, day=1)), event("Shift", at(15, day=1), at(19, day=1)))]
        text = agenda.brief_text(today, deadlines, pairs, ZONE, at(7, 30))
        self.assertTrue(text.startswith("Good morning, sir. Still today: 09:00 COMP 248 lecture, 14:00 Physics lab."))
        self.assertIn("Overdue: Pay internet bill.", text)
        self.assertIn("Due today: Lab report (17:00).", text)
        self.assertIn("Clash ahead: Wed 23 Dec 14:00: Physics lab overlaps Shift.", text)
        self.assertTrue(text.endswith("Suggested focus: Pay internet bill, before COMP 248 lecture at 09:00."))
        focused = agenda.brief_text(today, deadlines, pairs, ZONE, at(7, 30), focus="Finish the lab report first.")
        self.assertTrue(focused.endswith("Suggested focus: Finish the lab report first."))
        echoed = agenda.brief_text(today, deadlines, pairs, ZONE, at(7, 30), focus="Focus on the lab report.")
        self.assertTrue(echoed.endswith("Suggested focus: The lab report."))


class ReminderCalendarTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        start = DAY.replace(tzinfo=None)
        (root / "cal.ics").write_text(ics(
            ("lab", "Physics lab", start + timedelta(hours=14), start + timedelta(hours=16)),
            ("shift", "Shift at work", start + timedelta(hours=15), start + timedelta(hours=19)),
            ("lab-copy", "Physics lab", start + timedelta(hours=14), start + timedelta(hours=16)),
        ), encoding="utf-8", newline="")
        self.calendar = CalendarSource(str(root), "cal.ics", "America/New_York")
        self.now = at(6)
        self.alerts, self.notices, self.focus_calls = [], [], []

    def service(self, **settings):
        values = {"IRIS_TIMEZONE": "America/New_York", "IRIS_AUTO_REMINDERS": "true", **settings}
        return ReminderService(Path(self.tmp.name) / "data", values, clock=lambda: self.now.timestamp(),
                               notifier=lambda title, text: self.alerts.append((title, text)),
                               calendar=self.calendar, focus=self.focus,
                               phone_notice=lambda: self.notices.append("notice"))

    def focus(self, facts):
        self.focus_calls.append(facts)
        return "Leave early for the lab."

    def test_heads_up_arrives_within_the_lead_and_never_late(self):
        service = self.service(IRIS_BRIEF_TIME="off")
        self.now = at(13, 40)
        self.assertEqual([r for r in service.tick() if r["kind"] == "event"], [])
        self.now = at(13, 52)
        events = [r for r in service.tick() if r["kind"] == "event"]
        self.assertEqual(len(events), 1)  # the copy from another calendar is not a second alert
        self.assertIn("Physics lab starts in 8 minutes", events[0]["message"])
        self.assertIn("It overlaps Shift at work (15:00)", events[0]["message"])
        self.assertEqual(events[0]["sms_state"], "disabled")
        self.now = at(15, 5)                          # IRIS was closed at 14:50: no late heads-up
        late = ReminderService(Path(self.tmp.name) / "late", {"IRIS_BRIEF_TIME": "off"},
                               clock=lambda: self.now.timestamp(), calendar=self.calendar)
        self.assertEqual([r for r in late.tick() if r["kind"] == "event" and "Shift" in r["message"]], [])

    def test_daily_brief_with_focus_window_alert_and_content_free_phone_notice(self):
        service = self.service(IRIS_BRIEF_TIME="07:30", IRIS_EVENT_LEAD_MINUTES="0")
        self.assertEqual(service.tick(), [])          # 06:00: not yet
        self.now = at(7, 31)
        service._prepare_focus(service._entities())
        brief = [r for r in service.tick() if r["kind"] == "brief"]
        self.assertEqual(len(brief), 1)
        text = brief[0]["message"]
        self.assertIn("Still today: 14:00 Physics lab, 15:00 Shift at work.", text)
        self.assertIn("Physics lab overlaps Shift at work", text)
        self.assertTrue(text.endswith("Suggested focus: Leave early for the lab."))
        self.assertNotIn("Leave early", self.focus_calls[0])  # facts go in, never earlier output
        service._deliver_desktop_alerts()
        self.assertEqual(self.alerts[0][0], "IRIS daily brief")
        self.assertEqual(self.notices, ["notice"])     # the phone gets only "IRIS has an update"
        service.acknowledge(brief[0]["id"])
        self.now = at(9)
        self.assertEqual([r for r in service.tick() if r["kind"] == "brief"], [])  # once a day

    def test_focus_is_asked_once_a_day_and_bad_output_is_dropped(self):
        service = self.service(IRIS_BRIEF_TIME="07:30", IRIS_EVENT_LEAD_MINUTES="0")
        calls = []
        service.focus = lambda facts: calls.append(facts) or "line one\nline two"
        self.now = at(8)
        service._prepare_focus(service._entities())
        service._prepare_focus(service._entities())
        self.assertEqual(len(calls), 1)
        brief = [r for r in service.tick() if r["kind"] == "brief"][0]
        self.assertNotIn("line one", brief["message"])
        self.assertTrue(brief["message"].endswith(  # IRIS's own fallback suggestion
            "Suggested focus: sort out the clash between Physics lab and Shift at work."))

    def rain(self, service, window="15:00-18:00 light rain (up to 80%)"):
        service._weather = (self.now.timestamp(), {"status": "ok", "date": "2026-12-22", "precipitation_windows": [window]})

    def kinds(self, service):
        return [r["kind"] for r in service.tick()]

    def test_rain_before_going_out(self):
        service = self.service(IRIS_BRIEF_TIME="off", IRIS_EVENT_LEAD_MINUTES="0")
        self.now = at(12, 30)
        self.rain(service)
        self.assertEqual(self.kinds(service), [])                      # too early
        self.now = at(13, 5)
        self.rain(service)
        nudges = [r for r in service.tick() if r["kind"] == "weather"]
        self.assertEqual(len(nudges), 1)                                # one nudge, not one per event
        self.assertIn("light rain from 15:00", nudges[0]["message"])
        self.assertIn("Take an umbrella", nudges[0]["message"])
        self.assertEqual(nudges[0]["sms_state"], "disabled")

    def test_no_rain_no_nudge(self):
        service = self.service(IRIS_BRIEF_TIME="off", IRIS_EVENT_LEAD_MINUTES="0")
        self.now = at(13, 5)
        service._weather = (self.now.timestamp(), {"status": "ok", "date": "2026-12-22", "precipitation_windows": []})
        self.assertEqual(self.kinds(service), [])

    def test_quiet_hours_hold_proactive_nudges_but_not_own_reminders(self):
        service = self.service(IRIS_BRIEF_TIME="off", IRIS_QUIET_HOURS="13:00-15:00")
        self.now = at(13, 52)
        self.assertNotIn("event", self.kinds(service))
        loud = self.service(IRIS_BRIEF_TIME="off", IRIS_QUIET_HOURS="22:00-07:00")
        self.assertIn("event", self.kinds(loud))

    def test_daily_cap(self):
        service = self.service(IRIS_BRIEF_TIME="off", IRIS_NUDGES_PER_DAY="0")
        self.now = at(13, 52)
        self.assertNotIn("event", self.kinds(service))

    def test_one_switch_turns_proactive_nudges_off(self):
        service = self.service(IRIS_NUDGES="off", IRIS_BRIEF_TIME="07:30")
        self.now = at(13, 52)
        self.rain(service)
        self.assertEqual(self.kinds(service), [])

    def test_weather_is_never_fetched_inside_tick(self):
        service = self.service(IRIS_BRIEF_TIME="off")
        self.now = at(13, 5)
        with mock.patch("iris.weather.forecast", side_effect=AssertionError("network in tick")):
            service.tick()

    def test_without_a_calendar_nothing_changes(self):
        service = ReminderService(Path(self.tmp.name) / "plain", {"IRIS_TIMEZONE": "America/New_York"},
                                  clock=lambda: at(13, 55).timestamp())
        self.assertEqual(service.tick(), [])


if __name__ == "__main__":
    unittest.main()
