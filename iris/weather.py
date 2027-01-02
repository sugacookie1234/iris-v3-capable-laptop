"""Weather for IRIS: Open-Meteo (free, no key), facts computed here so the model never guesses them.

Location, first found wins: IRIS_WEATHER_LATITUDE/IRIS_WEATHER_LONGITUDE, IRIS_WEATHER_CITY, or a
"City: ..." / "I live in ..." line in the owner's IRIS/About me note. Only coordinates (and, once,
the city name for geocoding) leave the laptop; requests reuse the dashboard's guarded fetch
(HTTPS to two fixed Open-Meteo addresses, no redirects, size-capped) and are cached for 15 minutes.
"""
from __future__ import annotations

from datetime import datetime
from functools import partial
from pathlib import Path
import re
import time
from urllib.parse import urlencode

from iris.tools.models import ArgumentType, AuthorityLevel, ToolArgument, ToolSpec

WEATHER_PERMISSIONS = frozenset({"weather.read"})
_CITY_LINE = re.compile(r"^\s*[-*]?\s*(?:city|location|home city|i live in|based in|lives? in)\s*[:\-]?\s*"
                        r"([A-Za-zÀ-ÿ' .-]{2,60}?)(?:,\s*[A-Za-zÀ-ÿ' .-]{2,40})?\s*\.?\s*$", re.I | re.M)
_geo_cache: dict[str, tuple[float, float, str]] = {}
_forecast_cache: dict[tuple, tuple[float, dict]] = {}
CACHE_SECONDS = 900


def _about_me_city(settings) -> str | None:
    vault = settings.get("IRIS_OBSIDIAN_VAULT") or settings.get("IRIS_OBSIDIAN_ROOT")
    if not vault:
        return None
    try:
        text = (Path(vault) / "IRIS" / "About me.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    match = _CITY_LINE.search(text)
    return match.group(1).strip() if match else None


def _geocode(city: str) -> dict | None:
    from iris.desktop.dashboard import _coordinates, _fetch_json
    city = (city or "").strip()
    if not city or len(city) > 60 or not re.fullmatch(r"[A-Za-zÀ-ÿ' .-]+", city):
        return None
    if city.lower() not in _geo_cache:
        payload = _fetch_json("https://geocoding-api.open-meteo.com/v1/search?"
                              + urlencode({"name": city, "count": 1, "language": "en", "format": "json"}))
        found = (payload.get("results") or [None])[0]
        if not found:
            return None
        latitude, longitude = _coordinates(found["latitude"], found["longitude"])
        _geo_cache[city.lower()] = (latitude, longitude, str(found.get("name") or city)[:60])
    latitude, longitude, name = _geo_cache[city.lower()]
    return {"latitude": latitude, "longitude": longitude, "name": name}


def location(settings, place: str | None = None) -> dict | None:
    """{'latitude', 'longitude', 'name', 'source', 'note'} or None when no place is known.

    A place named in the request wins; then fixed coordinates; then Windows Location Services;
    then the owner's city (setting or About me); then IRIS_LOCATION_FALLBACK.
    """
    from iris.desktop.dashboard import _coordinates
    from iris.location import NOTES, windows_location
    if place:
        found = _geocode(place)
        return dict(found, source="named", note="") if found else None
    lat, lon = settings.get("IRIS_WEATHER_LATITUDE"), settings.get("IRIS_WEATHER_LONGITUDE")
    if lat and lon:
        try:
            latitude, longitude = _coordinates(float(lat), float(lon))
            return {"latitude": latitude, "longitude": longitude, "source": "settings", "note": "",
                    "name": settings.get("IRIS_WEATHER_CITY") or "your saved location"}
        except (TypeError, ValueError):
            pass
    here = windows_location(settings)
    if here["state"] == "ok":
        latitude, longitude = _coordinates(here["latitude"], here["longitude"])
        return {"latitude": latitude, "longitude": longitude, "name": "your current location",
                "source": "windows", "note": ""}
    for source, city in (("city", settings.get("IRIS_WEATHER_CITY") or _about_me_city(settings)),
                         ("fallback", settings.get("IRIS_LOCATION_FALLBACK"))):
        found = _geocode(city or "")
        if found:
            return dict(found, source=source, note=NOTES.get(here["state"], ""))
    return None


def _load(latitude, longitude) -> dict:
    from iris.desktop.dashboard import _fetch_json
    return _fetch_json("https://api.open-meteo.com/v1/forecast?" + urlencode(dict(
        latitude=latitude, longitude=longitude, timezone="auto", forecast_days=2,
        temperature_unit="celsius", wind_speed_unit="kmh", precipitation_unit="mm",
        current="temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
        hourly="temperature_2m,apparent_temperature,precipitation_probability,precipitation,snowfall,weather_code",
        daily="temperature_2m_max,temperature_2m_min,snowfall_sum,precipitation_sum,weather_code")))


def _windows(hours) -> list[str]:
    """Consecutive hours with precipitation, e.g. '15:00-19:00 light snow (up to 70%)'."""
    from iris.desktop.dashboard import _condition
    windows, current = [], None
    for hour in hours:
        wet = hour["snow"] > 0 or hour["precip"] >= 0.1 or (hour["chance"] or 0) >= 50
        if wet and current and hour["time"].hour == current["end"].hour + 1:
            current.update(end=hour["time"], chance=max(current["chance"], hour["chance"] or 0),
                           snow=current["snow"] or hour["snow"] > 0)
        elif wet:
            current = {"start": hour["time"], "end": hour["time"], "chance": hour["chance"] or 0,
                       "snow": hour["snow"] > 0, "code": hour["code"]}
            windows.append(current)
    text = []
    for window in windows[:4]:
        kind = _condition(window["code"]).lower() if window["code"] in range(51, 100) else (
            "snow" if window["snow"] else "rain")
        end = window["end"].hour + 1
        text.append(f"{window['start']:%H}:00-{end % 24:02d}:00 {kind} (up to {window['chance']:.0f}%)")
    return text


def forecast(settings, day: str = "today", *, place: str | None = None, now: datetime | None = None,
             loader=None) -> dict:
    from iris.desktop.dashboard import _condition
    from iris.security.guard import LockdownActive, ensure_not_locked
    if day not in ("today", "tomorrow"):
        raise ValueError("day must be today or tomorrow.")
    try:
        ensure_not_locked("Open-Meteo (weather)")
    except LockdownActive as locked:
        return {"status": "unavailable", "message": str(locked)}
    try:
        where = location(settings, place)
    except (OSError, ValueError, KeyError, TypeError):
        return {"status": "unavailable", "message": "The weather service could not be reached."}
    if where is None:
        if place:
            return {"status": "unknown_place", "message": f"I could not find a place called {place[:60]!r}."}
        from iris.location import HELP, windows_location
        return {"status": "no_location", "message": "I don't know where you are, and no city is set. "
                + HELP.get(windows_location(settings)["state"], HELP["unavailable"])
                + " Or name a city in your question, or add 'City: ...' to About me."}
    try:
        key = (where["latitude"], where["longitude"])
        cached = _forecast_cache.get(key)
        if loader is None and cached and time.monotonic() - cached[0] < CACHE_SECONDS:
            data = cached[1]
        else:
            data = (loader or _load)(where["latitude"], where["longitude"])
            if loader is None:
                _forecast_cache[key] = (time.monotonic(), data)
        hourly, daily = data["hourly"], data["daily"]
        index = 0 if day == "today" else 1
        date = daily["time"][index]
        local_now = now or datetime.fromisoformat(data["current"]["time"])
        hours = [{"time": datetime.fromisoformat(t), "chance": hourly["precipitation_probability"][i],
                  "precip": hourly["precipitation"][i] or 0, "snow": hourly["snowfall"][i] or 0,
                  "code": hourly["weather_code"][i], "temp": hourly["temperature_2m"][i]}
                 for i, t in enumerate(hourly["time"]) if t.startswith(date)]
        if day == "today":
            hours = [h for h in hours if h["time"].replace(minute=0) >= local_now.replace(minute=0, second=0, microsecond=0, tzinfo=None)]
        result = {"status": "ok", "location": where["name"], "location_source": where["source"],
                  "timezone": data.get("timezone"), "day": day, "date": date,
                  "high_c": daily["temperature_2m_max"][index], "low_c": daily["temperature_2m_min"][index],
                  "condition": _condition(int(daily["weather_code"][index])),
                  "snow_cm": round(sum(h["snow"] for h in hours), 1),
                  "precipitation_mm": round(sum(h["precip"] for h in hours), 1),
                  "precipitation_windows": _windows(hours), "source": "Open-Meteo"}
        if where.get("note"):
            result["location_note"] = f"Using {where['name']}: {where['note']}."
        if day == "today":
            current = data["current"]
            result.update(now_c=current["temperature_2m"], feels_like_c=current["apparent_temperature"],
                          now_condition=_condition(int(current["weather_code"])), wind_kph=current["wind_speed_10m"])
        return result
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return {"status": "unavailable", "message": "The weather service could not be reached."}


def register_weather(registry, settings) -> None:
    registry.register(ToolSpec(
        name="weather_forecast",
        description=("Weather where the owner is (or a city they name) today or tomorrow: now and feels-like, high/low, "
                     "rain or snow with timing and amounts. Read-only (Open-Meteo)."),
        authority=AuthorityLevel.GREEN, reversible=True, side_effects=(), required_permissions=("weather.read",),
        timeout=20, arguments=(ToolArgument("day", "today or tomorrow (default today).", ArgumentType.STRING, False),
                               ToolArgument("place", "A city the owner named, e.g. Toronto (default: where they are).",
                                            ArgumentType.STRING, False)),
    ), partial(_tool, dict(settings)))


def _tool(settings, day: str = "today", place: str = "") -> dict:
    return forecast(settings, day, place=place or None)


WEATHER_WORDS = re.compile(r"\b(?:weather|forecast|snow\w*|rain\w*|raining|umbrella|cold outside|hot outside|"
                           r"temperature outside|how cold|how hot|jacket|coat|storm|sunny|freezing|degrees outside|"
                           r"wind chill|feels like outside|dress (?:warm|warmly|light)|bundle up|"
                           r"wear (?:a )?(?:coat|jacket|boots|layers))\b", re.I)


def is_weather_request(text: str) -> bool:
    return bool(WEATHER_WORDS.search(text or "")) and not re.search(r"\b(?:don't|do not)\s+(?:check|tell)\b",
                                                                     text or "", re.I)
