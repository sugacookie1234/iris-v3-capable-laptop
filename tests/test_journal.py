"""IRIS remembers earlier sessions: "you reminded me to sleep yesterday"."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest
from zoneinfo import ZoneInfo

from iris.memory.journal import Journal, enabled
import tests.test_agent_loop as agent_loop
from tests.test_agent_loop import answer

ZONE = ZoneInfo("America/New_York")


class Clock:
    def __init__(self, when):
        self.now = when

    def __call__(self):
        return self.now


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.clock = Clock(datetime(2026, 12, 22, 23, 40, tzinfo=ZONE).astimezone(timezone.utc))
        self.journal = Journal(Path(self.temp.name) / "j.sqlite3", clock=self.clock)
        self.journal.add("I'm going to stay up late coding tonight.",
                         "I'd suggest getting some sleep, sir. You have class at 10:15.", "last-night")
        self.clock.now += timedelta(hours=10)  # the next morning, a new session

    def test_a_past_reference_recalls_yesterdays_exchange(self):
        text = self.journal.recall("Did you remind me to sleep yesterday?", "today", ZONE)
        self.assertIn("getting some sleep", text)
        self.assertIn("Tue 22 Dec 23:40", text)

    def test_the_last_session_is_always_available_but_not_this_one(self):
        self.journal.add("What's 2+2?", "4, sir.", "today")
        text = self.journal.recall("Good morning", "today", ZONE)
        self.assertIn("stay up late coding", text)            # where the last session left off
        self.assertNotIn("2+2", text)                         # this session is already in the chat history

    def test_secrets_are_blanked_before_saving(self):
        key = "-".join(("sk", "or", "v1", "0123456789abcdef" * 4))
        self.journal.add(f"My key is {key}", "Noted.", "today")
        with closing(sqlite3.connect(self.journal.path)) as db:
            stored = " ".join(row[0] for row in db.execute("SELECT owner FROM exchanges"))
        self.assertNotIn("0123456789abcdef" * 4, stored)

    def test_old_exchanges_expire_and_forget_all_clears(self):
        self.clock.now += timedelta(days=31)
        self.journal.add("hello", "Hello, sir.", "later")
        self.assertNotIn("stay up late", self.journal.recall("what did we talk about last week?", "x", ZONE))
        self.assertEqual(self.journal.forget_all(), 1)
        self.assertEqual(self.journal.recall("what did we talk about?", "x", ZONE), "")

    def test_off_switch(self):
        self.assertFalse(enabled({"IRIS_JOURNAL": "off"}))
        self.assertTrue(enabled({}))


class EngineJournalTests(unittest.TestCase):
    setUp, tearDown = agent_loop.AgentLoopTests.setUp, agent_loop.AgentLoopTests.tearDown
    brain = agent_loop.AgentLoopTests.brain

    def test_earlier_conversations_reach_the_model(self):
        brain, provider = self.brain([answer("Yes, sir. Last night I suggested you get some sleep.")])
        journal = Journal(Path(self.tmp.name) / "j.sqlite3")
        journal.add("I'm going to stay up late coding.", "I'd suggest getting some sleep, sir.", "last-night")
        brain._journal, brain._journal_session = journal, "today"
        brain.respond("Did you remind me to sleep yesterday?")
        self.assertIn("I'd suggest getting some sleep", provider.requests[0].messages[0].content)


if __name__ == "__main__":
    unittest.main()
