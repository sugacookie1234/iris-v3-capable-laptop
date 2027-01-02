"""Location: Windows when allowed, otherwise the owner's city or fallback; always says which; private."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from iris import location, weather


class FakeWindows:
    """Stands in for the Windows location query; returns what Windows would report."""

    def __init__(self, answer):
        self.answer, self.calls = answer, 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        return mock.Mock(stdout=json.dumps(self.answer))


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class WindowsLocationTests(unittest.TestCase):
    def setUp(self):
        location.forget()
        self.addCleanup(location.forget)
        self.clock = Clock()

    def ask(self, answer, settings=None, blocked=""):
        fake = FakeWindows(answer)
        with mock.patch.object(location.os, "name", "nt"):
            result = location.windows_location(settings or {}, runner=fake, now=self.clock, blocked=lambda: blocked)
        return result, fake

    def test_granted_gives_rounded_coordinates(self):
        result, _ = self.ask({"permission": "Granted", "status": "Ready", "latitude": 45.5089, "longitude": -73.5617})
        self.assertEqual(result, {"state": "ok", "latitude": 45.51, "longitude": -73.56})

    def test_denied_and_unavailable(self):
        self.assertEqual(self.ask({"permission": "Denied", "status": "NoData"})[0], {"state": "denied"})
        location.forget()
        self.assertEqual(self.ask({"permission": "Granted", "status": "NoData"})[0], {"state": "unavailable"})

    def test_the_switch_that_is_off_is_named(self):
        def reader(*off):
            return lambda root, key: "Deny" if (root, key.endswith("NonPackaged")) in off else "Allow"
        device, account, apps = ("HKEY_LOCAL_MACHINE", False), ("HKEY_CURRENT_USER", False), ("HKEY_CURRENT_USER", True)
        with mock.patch.object(location.os, "name", "nt"):
            for off, state in (((device,), "device_off"), ((account,), "denied"), ((apps,), "apps_off"),
                               ((device, account, apps), "device_off"), ((), "")):
                self.assertEqual(location.blocked_by(reader(*off)), state)
        for state in ("device_off", "denied", "apps_off"):
            location.forget()
            self.assertEqual(self.ask({"permission": "Denied"}, blocked=state)[0], {"state": state})
            self.assertIn(state, location.NOTES)
            with mock.patch("iris.location.windows_location", return_value={"state": state}):
                self.assertIn(location.HELP[state], weather.forecast({})["message"])

    def test_turning_location_on_is_noticed_within_seconds(self):
        self.ask({"permission": "Denied", "status": "NoData"}, blocked="device_off")
        on = {"permission": "Granted", "latitude": 45.51, "longitude": -73.56}
        self.clock.now = 5
        self.assertEqual(self.ask(on)[0], {"state": "device_off"})       # the same reply does not ask twice
        self.clock.now = location.RETRY_SECONDS + 1
        self.assertEqual(self.ask(on)[0]["state"], "ok")

    def test_off_never_asks_windows(self):
        result, fake = self.ask({"permission": "Granted", "latitude": 1, "longitude": 2}, {"IRIS_LOCATION": "off"})
        self.assertEqual(result, {"state": "off"})
        self.assertEqual(fake.calls, 0)

    def test_a_changed_location_is_picked_up_after_the_cache_expires(self):
        first, fake = self.ask({"permission": "Granted", "latitude": 45.51, "longitude": -73.56})
        self.clock.now = 60
        same, _ = self.ask({"permission": "Granted", "latitude": 43.65, "longitude": -79.38})
        self.assertEqual(same, first)                                    # within 15 minutes: no new query
        self.clock.now = location.CACHE_SECONDS + 61
        moved, _ = self.ask({"permission": "Granted", "latitude": 43.65, "longitude": -79.38})
        self.assertEqual((moved["latitude"], moved["longitude"]), (43.65, -79.38))

    def test_the_windows_query_itself_rounds_before_python_sees_coordinates(self):
        self.assertIn("[math]::Round($p.Latitude,2)", location._WINDOWS_QUERY)
        self.assertIn("[math]::Round($p.Longitude,2)", location._WINDOWS_QUERY)

    def test_nothing_is_written_to_disk(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("builtins.open") as opened:
            self.ask({"permission": "Granted", "latitude": 45.51, "longitude": -73.56})
            opened.assert_not_called()
            self.assertEqual(list(Path(folder).iterdir()), [])


class WeatherPlaceTests(unittest.TestCase):
    def setUp(self):
        location.forget()
        self.addCleanup(location.forget)
        weather._geo_cache.update({"montreal": (45.51, -73.59, "Montreal"), "vancouver": (49.25, -123.12, "Vancouver")})

    def where(self, state, settings, place=None):
        with mock.patch("iris.location.windows_location", return_value=state):
            return weather.location(settings, place)

    def test_windows_wins_when_allowed(self):
        here = self.where({"state": "ok", "latitude": 43.65, "longitude": -79.38}, {"IRIS_LOCATION_FALLBACK": "Montreal"})
        self.assertEqual((here["source"], here["name"]), ("windows", "your current location"))

    def test_denied_falls_back_and_says_why(self):
        here = self.where({"state": "denied"}, {"IRIS_LOCATION_FALLBACK": "Montreal"})
        self.assertEqual((here["source"], here["name"]), ("fallback", "Montreal"))
        self.assertIn("Windows location is turned off", here["note"])

    def test_a_named_place_wins_over_everything(self):
        here = self.where({"state": "ok", "latitude": 43.65, "longitude": -79.38},
                          {"IRIS_LOCATION_FALLBACK": "Montreal"}, place="Vancouver")
        self.assertEqual((here["source"], here["name"]), ("named", "Vancouver"))

    def test_the_owners_city_comes_before_the_fallback(self):
        here = self.where({"state": "unavailable"}, {"IRIS_WEATHER_CITY": "Vancouver", "IRIS_LOCATION_FALLBACK": "Montreal"})
        self.assertEqual((here["source"], here["name"]), ("city", "Vancouver"))

    def test_nothing_known(self):
        self.assertIsNone(self.where({"state": "off"}, {}))

    def test_named_place_detection(self):
        from iris.brain.engine import NAMED_PLACE, NOT_PLACES
        found = NAMED_PLACE.search("What's the weather in New York tomorrow?")
        self.assertEqual(found.group(1), "New York")
        self.assertIn(NAMED_PLACE.search("Is it cold in Monday?").group(1).lower(), NOT_PLACES)


if __name__ == "__main__":
    unittest.main()
