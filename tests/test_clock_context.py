"""The model is given the real local time with every message, so it never guesses."""
from datetime import datetime
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from iris.brain.engine import IRISBrain
from iris.terminal import create_brain, load_config


def brain(zone="America/Toronto"):
    # IRIS_CLOCK=fixed: these tests check the IRIS_TIMEZONE path; the laptop-clock path is in test_clock.
    return create_brain(load_config({"IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_MODEL": "m",
                                     "IRIS_TIMEZONE": zone, "IRIS_CLOCK": "fixed"}))


class FixedClock(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 12, 19, 20, 32, tzinfo=ZoneInfo("America/Toronto")).astimezone(tz)


class ClockContextTests(unittest.TestCase):
    def test_prompt_states_local_time_and_part_of_day(self):
        with patch("datetime.datetime", FixedClock), patch("iris.clock.datetime", FixedClock):
            text = brain()._clock_context()
        self.assertIn("Saturday 19 December 2026, 20:32 (America/Toronto)", text)
        self.assertIn("it is evening", text)
        self.assertIn("never invent a time", text)

    def test_every_request_carries_it(self):
        b = brain()
        sent = []

        def generate(**kwargs):
            sent.append(kwargs["messages"][0].content)
            from iris.brain.llm import LLMResponse
            return LLMResponse("Good evening.", "terminal", "m")

        with patch.object(b._llm_registry, "generate", side_effect=generate):
            b.respond("hello there")
        self.assertIn("# Current local time", sent[0])

    def test_invalid_zone_falls_back_to_the_system_clock(self):
        b = brain()
        b._timezone = "Not/AZone"
        self.assertIn("# Current local time", b._clock_context())

    def test_brain_without_terminal_setup_still_has_a_clock(self):
        self.assertIn("# Current local time", IRISBrain._clock_context(object.__new__(IRISBrain)))


if __name__ == "__main__":
    unittest.main()
