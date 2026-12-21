"""Schedule questions: IRIS looks up the right day itself, and the tool gives local times only.

Found live on 2026-12-20 with the free model on the owner's calendars: "When do I wake up on
Saturday?" was answered without looking, weekdays were worked out wrongly, and a 23:00 local
event was read from its UTC time as "4:00 AM".
"""
from datetime import datetime, timezone
import tempfile
import unittest
from pathlib import Path

from iris.brain.engine import IRISBrain
from iris.brain.llm import LLMRegistry, ModelTarget
from iris.brain.model_policy import CouncilPlan, CouncilSeat, ModelPolicy
from iris.calendar import CalendarSource, list_events_for_tool, register_calendar, schedule_read_call
from iris.identity import load_identity
from iris.tools import ToolExecutor, ToolRegistry
from tests.test_agent_loop import ScriptedProvider, answer

ZONE = "America/Toronto"
SUNDAY = datetime(2026, 12, 20, 17, 0, tzinfo=timezone.utc)  # Sunday 20 December, 12:00 local


def arguments(text):
    call = schedule_read_call(text, ZONE, at=SUNDAY)
    return None if call is None else call.arguments


class RecognitionTests(unittest.TestCase):
    def test_days_are_resolved_from_the_owner_clock(self):
        self.assertEqual(arguments("When do I wake up on Saturday?"), {"date": "2026-12-26"})
        self.assertEqual(arguments("What's on Sunday?"), {"date": "2026-12-20"})
        self.assertEqual(arguments("Am I busy next Sunday?"), {"date": "2026-12-27"})
        self.assertEqual(arguments("What's on my calendar tomorrow?"), {"period": "tomorrow"})
        self.assertEqual(arguments("When do I sleep tonight?"), {"period": "today"})
        self.assertEqual(arguments("Any plans this weekend?"), {"period": "upcoming", "days": 1})
        self.assertEqual(arguments("What classes do I have next week?"), {"period": "upcoming", "days": 14})
        self.assertEqual(arguments("What's coming up?"), {"period": "upcoming", "days": 7})

    def test_other_messages_are_left_to_the_model(self):
        for text in ("Good evening, IRIS.", "I watched Saturday Night Live", "When do I usually sleep best?",
                     "Explain how trains work"):
            with self.subTest(text=text):
                self.assertIsNone(arguments(text))


class ToolOutputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        Path(self.tmp.name, "calendar.ics").write_bytes((
            "BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"
            "BEGIN:VEVENT\r\nUID:sleep\r\nDTSTART:20261222T040000Z\r\nDTEND:20261222T120000Z\r\nSUMMARY:Sleep\r\nEND:VEVENT\r\n"
            "BEGIN:VEVENT\r\nUID:hol\r\nDTSTART;VALUE=DATE:20261224\r\nDTEND;VALUE=DATE:20270111\r\nSUMMARY:Holiday\r\nEND:VEVENT\r\n"
            "END:VCALENDAR\r\n").encode())
        self.source = CalendarSource(self.tmp.name, "calendar.ics", ZONE)

    def test_local_times_and_weekdays_only(self):
        result = list_events_for_tool(self.source, "upcoming", 7, at=SUNDAY)
        self.assertEqual(result["today"], "Sunday 20 December 2026")
        by_title = {event["title"]: event for event in result["events"]}
        self.assertEqual(by_title["Sleep"]["when"], "Monday 21 December 2026, 23:00 to 07:00 on Tuesday 22 December 2026")
        self.assertEqual(by_title["Holiday"]["when"], "all day from Thursday 24 December 2026 to Sunday 10 January 2027")
        for event in result["events"]:
            self.assertNotIn("start", event)
            self.assertNotIn("end", event)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        Path(self.tmp.name, "calendar.ics").write_bytes(
            b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:w\r\nDTSTART:20300105T113000Z\r\n"
            b"SUMMARY:Wake\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")

    def brain(self):
        provider = ScriptedProvider([answer("You wake at 06:30.")])
        registry = LLMRegistry()
        registry.register(provider)
        target = ModelTarget("fake", "fake-model")
        policy = ModelPolicy(fast=target, deep=target, council=CouncilPlan(
            seats=(CouncilSeat("a", "One view.", target), CouncilSeat("b", "Another view.", target)), chairman=target))
        brain = IRISBrain(identity=load_identity(), model_policy=policy, llm_registry=registry,
                          tool_executor=ToolExecutor(register_calendar(ToolRegistry(), CalendarSource(
                              self.tmp.name, "calendar.ics", ZONE))),
                          tool_permissions=frozenset({"calendar.read"}))
        brain._timezone = ZONE
        return brain, provider

    def test_schedule_question_is_looked_up_before_the_model_answers(self):
        brain, provider = self.brain()
        result = brain.respond("When do I wake up on Saturday?")
        self.assertEqual(result.tool_result.plan.spec.name, "calendar_list")
        self.assertEqual(len(provider.requests), 1, "one model call, given the calendar result")
        tool_messages = [m for m in provider.requests[0].messages if m.role.value == "tool"]
        self.assertEqual(len(tool_messages), 1)
        self.assertIn('"today"', tool_messages[0].content)

    def test_small_talk_is_not_looked_up(self):
        brain, provider = self.brain()
        result = brain.respond("Good evening, IRIS.")
        self.assertIsNone(result.tool_result)
        self.assertFalse(any(m.role.value == "tool" for m in provider.requests[0].messages))


if __name__ == "__main__":
    unittest.main()
