"""IRIS's clock follows the laptop's time zone while running, or IRIS_TIMEZONE when fixed."""
from datetime import timedelta
import unittest
from unittest import mock

from iris import clock
import tests.test_agent_loop as agent_loop
from tests.test_agent_loop import answer


class ClockTests(unittest.TestCase):
    def test_reads_windows_fresh_each_call(self):
        zones = iter([(-300, "Eastern Standard Time"), (-480, "Pacific Standard Time")])
        first = clock.now_local("America/New_York", probe=lambda: next(zones))
        second = clock.now_local("America/New_York", probe=lambda: next(zones))
        self.assertEqual(first.utcoffset(), timedelta(hours=-5))
        self.assertEqual(second.utcoffset(), timedelta(hours=-8))          # changed without a restart
        self.assertEqual(second.tzname(), "Pacific Standard Time")

    def test_fixed_mode_uses_iris_timezone(self):
        now = clock.now_local("Asia/Tokyo", "fixed", probe=lambda: (-300, "Eastern Standard Time"))
        self.assertEqual(now.utcoffset(), timedelta(hours=9))

    def test_falls_back_when_windows_cannot_say(self):
        now = clock.now_local("Europe/London", probe=lambda: None)
        self.assertIn(now.utcoffset(), (timedelta(0), timedelta(hours=1)))

    def test_real_windows_reading_matches_the_system(self):
        found = clock.windows_zone()
        if found is None:
            self.skipTest("not Windows")
        from datetime import datetime
        self.assertEqual(timedelta(minutes=found[0]), datetime.now().astimezone().utcoffset())


class EngineClockTests(unittest.TestCase):
    setUp, tearDown = agent_loop.AgentLoopTests.setUp, agent_loop.AgentLoopTests.tearDown
    brain = agent_loop.AgentLoopTests.brain

    def test_a_time_zone_change_reaches_the_next_message(self):
        brain, provider = self.brain([answer("It is morning."), answer("It is morning.")])
        laptop = {"zone": (-300, "Eastern Standard Time")}  # what Windows reports right now
        with mock.patch("iris.clock.windows_zone", side_effect=lambda: laptop["zone"]):
            brain.respond("What time is it?")
            laptop["zone"] = (-480, "Pacific Standard Time")  # the laptop's time zone changes
            brain.respond("What time is it now?")
        first, second = (request.messages[0].content for request in provider.requests)
        self.assertIn("Eastern Standard Time", first)
        self.assertIn("Pacific Standard Time", second)


if __name__ == "__main__":
    unittest.main()
