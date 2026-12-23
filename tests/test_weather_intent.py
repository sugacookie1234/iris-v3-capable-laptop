"""Weather facts, implied requests, the instant acknowledgement and greeting awareness."""
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from iris import weather
import tests.test_agent_loop as agent_loop
from tests.test_agent_loop import answer, calls


def sample(day="2026-12-23"):
    hours = [f"{day}T{h:02d}:00" for h in range(24)] + [f"2026-12-24T{h:02d}:00" for h in range(24)]
    snow = [0.0] * 48
    for h in range(15, 19):
        snow[h] = 0.5
    return {
        "current": {"time": f"{day}T08:00", "temperature_2m": -6.0, "apparent_temperature": -12.0,
                    "weather_code": 3, "wind_speed_10m": 14.0},
        "hourly": {"time": hours, "temperature_2m": [-5.0] * 48, "apparent_temperature": [-10.0] * 48,
                   "precipitation_probability": [80 if 15 <= i < 19 else 5 for i in range(48)],
                   "precipitation": [0.4 if 15 <= i < 19 else 0.0 for i in range(48)], "snowfall": snow,
                   "weather_code": [71 if 15 <= i < 19 else 3 for i in range(48)]},
        "daily": {"time": [day, "2026-12-24"], "temperature_2m_max": [-4.0, -1.0], "temperature_2m_min": [-9.0, -7.0],
                  "snowfall_sum": [2.0, 0.0], "precipitation_sum": [1.6, 0.0], "weather_code": [71, 3]},
    }


class WeatherFactsTests(unittest.TestCase):
    def setUp(self):
        weather._geo_cache["testville"] = (45.5, -73.57, "Testville")

    def test_snow_timing_amount_and_feels_like_are_computed(self):
        facts = weather.forecast({"IRIS_WEATHER_CITY": "Testville"}, "today",
                                 now=datetime(2026, 12, 23, 8, 0), loader=lambda lat, lon: sample())
        self.assertEqual(facts["status"], "ok")
        self.assertEqual(facts["precipitation_windows"], ["15:00-19:00 light snow (up to 80%)"])
        self.assertEqual(facts["snow_cm"], 2.0)
        self.assertEqual((facts["high_c"], facts["low_c"], facts["feels_like_c"]), (-4.0, -9.0, -12.0))

    def test_city_from_about_me_and_none_when_unknown(self):
        with tempfile.TemporaryDirectory() as vault:
            (Path(vault) / "IRIS").mkdir()
            (Path(vault) / "IRIS" / "About me.md").write_text("# About me\n- City: Testville, Quebec\n", encoding="utf-8")
            self.assertEqual(weather.location({"IRIS_OBSIDIAN_VAULT": vault})["name"], "Testville")
        self.assertEqual(weather.forecast({}, "today")["status"], "no_location")

    def test_only_safe_city_names_are_sent(self):
        self.assertIsNone(weather.location({"IRIS_WEATHER_CITY": "Montreal; DROP TABLE"}))

    def test_musing_counts_as_a_weather_request(self):
        for text in ("I wonder what the weather is like today", "is it gonna snow?", "Should I bring an umbrella"):
            self.assertTrue(weather.is_weather_request(text), text)
        for text in ("What's 2 + 2?", "Good morning, IRIS.", "Add a task to buy snacks"):
            self.assertFalse(weather.is_weather_request(text), text)


class IntentAndAckTests(unittest.TestCase):
    setUp, tearDown = agent_loop.AgentLoopTests.setUp, agent_loop.AgentLoopTests.tearDown
    brain = agent_loop.AgentLoopTests.brain

    def weather_brain(self, script):
        from iris.tools.models import ToolSpec, AuthorityLevel, ToolArgument, ArgumentType
        brain, provider = self.brain(script)
        brain._tool_executor._registry.register(ToolSpec(
            name="weather_forecast", description="weather", authority=AuthorityLevel.GREEN, reversible=True,
            side_effects=(), required_permissions=(), timeout=10,
            arguments=(ToolArgument("day", "day", ArgumentType.STRING, False),)), _fake_weather)
        acks = []
        brain._ack = acks.append
        brain._timezone = "America/New_York"
        return brain, provider, acks

    def test_implied_weather_is_looked_up_with_an_instant_acknowledgement(self):
        brain, provider, acks = self.weather_brain([answer("Light snow from about 3 PM, sir.")])
        with mock.patch.object(type(brain), "_time_greeting", return_value="Good morning"):
            result = brain.respond("Good morning IRIS, I wonder what the weather is like today, is there gonna be any snow?")
        self.assertEqual(acks, ["Good morning, sir. Checking the weather now."])
        self.assertTrue(any("weather" in source for source in result.sources), result.sources)
        tool_messages = [m for m in provider.requests[0].messages if m.role.value == "tool"]
        self.assertTrue(tool_messages)                             # looked up before the model answered
        self.assertIn("Do not greet them again", provider.requests[0].messages[0].content)

    def test_plain_questions_get_no_acknowledgement(self):
        brain, _, acks = self.weather_brain([answer("4, sir.")])
        brain.respond("What's 2 + 2?")
        self.assertEqual(acks, [])

    def test_a_greeting_carries_todays_notable_facts(self):
        brain, provider, _ = self.weather_brain([answer("Good morning, sir.")])
        with mock.patch.object(type(brain), "_notable_today",
                               return_value="\n\n# The owner greeted you\n- Next event today: 10:15 COMP 248"):
            brain.respond("Good morning, IRIS.")
        self.assertIn("Next event today: 10:15 COMP 248", provider.requests[0].messages[0].content)

    def test_a_greeting_with_a_request_is_not_treated_as_only_a_greeting(self):
        from iris.brain.engine import GREETING_ONLY
        self.assertTrue(GREETING_ONLY.match("Good morning, IRIS."))
        self.assertFalse(GREETING_ONLY.match("Good morning, what's on my calendar?"))


def _fake_weather(day="today"):
    return {"status": "ok", "location": "Testville", "day": day, "high_c": -4, "low_c": -9, "snow_cm": 2.0,
            "precipitation_windows": ["15:00-19:00 light snow (up to 80%)"], "source": "Open-Meteo"}


if __name__ == "__main__":
    unittest.main()
