"""Where the owner is, for weather, greetings and anything that depends on place.

Order: a place named in the request > IRIS_WEATHER_LATITUDE/LONGITUDE > Windows Location Services >
IRIS_WEATHER_CITY or a "City:" line in About me > IRIS_LOCATION_FALLBACK. Every answer says which.

Privacy:
- Windows is asked only when something needs a place, through Windows' own location permission
  (Settings > Privacy > Location). IRIS never changes that setting.
- Coordinates are rounded to 2 decimals (about 1 km) inside the Windows query, before they reach
  Python; they are kept in memory for at most CACHE_SECONDS, never written to disk or logs.
- IRIS_LOCATION=off: Windows location is never asked; the city or fallback is used.
"""
from __future__ import annotations

import json
import os
import subprocess
import threading
import time

CACHE_SECONDS = 15 * 60
_WINDOWS_QUERY = (
    "Add-Type -AssemblyName System.Device;"
    "$w=New-Object System.Device.Location.GeoCoordinateWatcher('Default');"
    "$null=$w.TryStart($false,[TimeSpan]::FromSeconds(6));$p=$w.Position.Location;"
    "$o=@{permission=[string]$w.Permission;status=[string]$w.Status};"
    "if(-not $p.IsUnknown){$o.latitude=[math]::Round($p.Latitude,2);$o.longitude=[math]::Round($p.Longitude,2)};"
    "$w.Stop();$w.Dispose();$o|ConvertTo-Json -Compress")

_cache: dict = {}
_lock = threading.Lock()


def _ask_windows(runner=subprocess.run) -> dict:
    if os.name != "nt":
        return {"permission": "Unavailable", "status": "NotSupported"}
    try:
        done = runner(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", _WINDOWS_QUERY],
                      capture_output=True, text=True, timeout=15,
                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return json.loads(done.stdout or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {"permission": "Unknown", "status": "Error"}


def windows_location(settings, *, runner=subprocess.run, now=time.monotonic) -> dict:
    """{'state': 'ok'|'off'|'denied'|'unavailable', 'latitude', 'longitude'} (rounded; memory only)."""
    if str(settings.get("IRIS_LOCATION", "on")).strip().lower() in ("off", "false", "0", "no"):
        return {"state": "off"}
    with _lock:
        cached = _cache.get("windows")
        if cached and now() - cached[0] < CACHE_SECONDS:
            return dict(cached[1])
        answer = _ask_windows(runner)
        if str(answer.get("permission")) == "Denied":
            result = {"state": "denied"}
        elif isinstance(answer.get("latitude"), (int, float)) and isinstance(answer.get("longitude"), (int, float)):
            result = {"state": "ok", "latitude": round(float(answer["latitude"]), 2),
                      "longitude": round(float(answer["longitude"]), 2)}
        else:
            result = {"state": "unavailable"}
        _cache["windows"] = (now(), result)  # a denial or failure is also remembered, so it is not re-asked
        return dict(result)


NOTES = {"off": "location is off in IRIS (IRIS_LOCATION=off)",
         "denied": "Windows location is turned off for this account",
         "unavailable": "Windows could not find a location just now"}


def forget() -> None:
    """Drop the remembered position (tests, or the owner turning location off)."""
    with _lock:
        _cache.clear()
