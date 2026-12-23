"""The owner's current local time, read fresh from Windows on every call.

Python reads the Windows time zone once, at start-up, so a running IRIS would not notice when the
laptop's time zone changes (travel with "Set time zone automatically", or a manual change). This
asks Windows directly each time (GetTimeZoneInformation), so the clock and greetings follow the
laptop. IRIS_CLOCK=fixed uses IRIS_TIMEZONE instead.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
import os


class _SystemTime(ctypes.Structure):
    _fields_ = [(name, wintypes.WORD) for name in
                ("year", "month", "day_of_week", "day", "hour", "minute", "second", "milliseconds")]


class _TimeZoneInformation(ctypes.Structure):
    _fields_ = [("Bias", wintypes.LONG), ("StandardName", wintypes.WCHAR * 32), ("StandardDate", _SystemTime),
                ("StandardBias", wintypes.LONG), ("DaylightName", wintypes.WCHAR * 32),
                ("DaylightDate", _SystemTime), ("DaylightBias", wintypes.LONG)]


def windows_zone() -> tuple[int, str] | None:
    """(UTC offset in minutes, Windows zone name) right now, or None when not available."""
    if os.name != "nt":
        return None
    info = _TimeZoneInformation()
    state = ctypes.windll.kernel32.GetTimeZoneInformation(ctypes.byref(info))
    if state == 0xFFFFFFFF:
        return None
    bias = info.Bias + (info.DaylightBias if state == 2 else info.StandardBias if state == 1 else 0)
    return -bias, (info.DaylightName if state == 2 else info.StandardName) or "local time"


def now_local(settings_zone: str | None, mode: str = "system", *, probe=None) -> datetime:
    """The current time as the owner's laptop shows it (or in IRIS_TIMEZONE when mode is 'fixed')."""
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    if mode != "fixed":
        found = (probe or windows_zone)()
        if found is not None:
            offset, name = found
            return datetime.now(timezone.utc).astimezone(timezone(timedelta(minutes=offset), name))
    try:
        if settings_zone:
            return datetime.now(ZoneInfo(settings_zone))
    except (ZoneInfoNotFoundError, ValueError):
        pass
    return datetime.now().astimezone()
