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
RETRY_SECONDS = 20  # a refusal or a failed look: short, so that turning location on is noticed straight away
_SWITCH = r"SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\location"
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


def _switch(root: str, key: str) -> str:
    import winreg
    try:
        with winreg.OpenKey(getattr(winreg, root), key) as found:
            return str(winreg.QueryValueEx(found, "Value")[0])
    except OSError:
        return ""


def blocked_by(read=_switch) -> str:
    """Which of Windows' three location switches is off: 'device_off', 'denied' (this account), 'apps_off' or ''.

    Only read, never changed. Windows itself answers just "Denied" for all three, and the one for the whole device
    can be off while the other two are on.
    """
    if os.name != "nt":
        return ""
    for state, root, key in (("device_off", "HKEY_LOCAL_MACHINE", _SWITCH), ("denied", "HKEY_CURRENT_USER", _SWITCH),
                             ("apps_off", "HKEY_CURRENT_USER", _SWITCH + r"\NonPackaged")):
        if read(root, key) == "Deny":
            return state
    return ""


def windows_location(settings, *, runner=subprocess.run, now=time.monotonic, blocked=blocked_by) -> dict:
    """{'state': 'ok'|'off'|'device_off'|'denied'|'apps_off'|'unavailable', 'latitude', 'longitude'} (rounded; memory only)."""
    if str(settings.get("IRIS_LOCATION", "on")).strip().lower() in ("off", "false", "0", "no"):
        return {"state": "off"}
    with _lock:
        cached = _cache.get("windows")
        if cached and now() - cached[0] < (CACHE_SECONDS if cached[1]["state"] == "ok" else RETRY_SECONDS):
            return dict(cached[1])
        answer = _ask_windows(runner)
        if str(answer.get("permission")) == "Denied":
            result = {"state": blocked() or "denied"}
        elif isinstance(answer.get("latitude"), (int, float)) and isinstance(answer.get("longitude"), (int, float)):
            result = {"state": "ok", "latitude": round(float(answer["latitude"]), 2),
                      "longitude": round(float(answer["longitude"]), 2)}
        else:
            result = {"state": "unavailable"}
        _cache["windows"] = (now(), result)  # a failure too, briefly: one reply may ask several times
        return dict(result)


NOTES = {"off": "location is off in IRIS (IRIS_LOCATION=off)",
         "device_off": "Windows location is turned off for the whole laptop",
         "denied": "Windows location is turned off for this account",
         "apps_off": "Windows does not let desktop apps use your location",
         "unavailable": "Windows could not find a location just now"}


_PAGE = "In Windows Settings > Privacy > Location, "
HELP = {"off": "Location is turned off in IRIS (IRIS_LOCATION=off).",
        "device_off": "Windows location is off for the whole laptop. " + _PAGE + "press Change under 'Location for this device is off'.",
        "denied": "Windows location is off for your account. " + _PAGE + "turn on 'Allow apps to access your location'.",
        "apps_off": "Windows is not letting desktop apps use your location. " + _PAGE
                    + "turn on 'Allow desktop apps to access your location'.",
        "unavailable": "Windows could not find your location just now. Check that Wi-Fi is on and try again."}


def forget() -> None:
    """Drop the remembered position (tests, or the owner turning location off)."""
    with _lock:
        _cache.clear()
