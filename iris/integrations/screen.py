"""Is the laptop's screen on and unlocked? Windows freezes Store apps such as Calculator while it is off.

Found live on 2027-01-01: every Calculator run with nobody at the laptop failed, because the screen had
timed out and the new window never started. `ready()` runs only inside an action the owner has approved. It
wakes the screen with a pointer movement of zero distance, which cannot click or type, and keeps it awake
until this process ends. It never unlocks anything: a locked laptop is refused.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
import time
import uuid

ON, OFF, DIMMED = 1, 0, 2
_DISPLAY = uuid.UUID("6fe69556-704a-47a0-8f24-c28d936fda47")  # GUID_CONSOLE_DISPLAY_STATE


class _Setting(ctypes.Structure):
    _fields_ = [("guid", ctypes.c_ubyte * 16), ("length", wintypes.DWORD), ("data", ctypes.c_ubyte * 4)]


_Callback = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)(
    wintypes.ULONG, ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(_Setting))


class _Subscription(ctypes.Structure):
    _fields_ = [("callback", _Callback), ("context", ctypes.c_void_p)]


def display():
    """ON, OFF, DIMMED, or None when Windows does not say. Windows reports the current state on subscribing."""
    if os.name != "nt":
        return None
    seen = []
    callback = _Callback(lambda context, kind, setting: (seen.append(setting.contents.data[0]), 0)[1])
    power, handle = ctypes.WinDLL("powrprof"), ctypes.c_void_p()
    guid = (ctypes.c_ubyte * 16)(*_DISPLAY.bytes_le)
    if power.PowerSettingRegisterNotification(ctypes.byref(guid), 2, ctypes.byref(_Subscription(callback, None)), ctypes.byref(handle)):
        return None
    for _ in range(20):
        if seen:
            break
        time.sleep(.02)
    power.PowerSettingUnregisterNotification(handle)
    return seen[-1] if seen else None


def locked() -> bool:
    """True at the lock screen, a password prompt or an administrator prompt: the owner's desktop is not in front."""
    if os.name != "nt":
        return False
    user = ctypes.WinDLL("user32")
    user.OpenInputDesktop.restype = wintypes.HANDLE
    user.CloseDesktop.argtypes = [wintypes.HANDLE]
    handle = user.OpenInputDesktop(0, False, 0x0100)  # DESKTOP_SWITCHDESKTOP
    if not handle:
        return True
    user.CloseDesktop(handle)
    return False


def _nudge() -> None:
    ctypes.WinDLL("user32").mouse_event(0x0001, 0, 0, 0, 0)  # MOUSEEVENTF_MOVE by nothing


def ready() -> str:
    """Empty when apps can run on the screen now, otherwise why not, in words for the owner."""
    if os.name != "nt":
        return ""
    if locked():
        return "The laptop is locked. Unlock it and ask me again."
    if display() == OFF:
        _nudge()
        for _ in range(10):
            time.sleep(.3)
            if display() != OFF:
                break
        else:
            return "The laptop's screen is off and would not wake, and Windows pauses apps while it is off."
        if locked():
            return "The laptop is locked. Unlock it and ask me again."
    ctypes.WinDLL("kernel32").SetThreadExecutionState(0x80000002)  # ES_CONTINUOUS | ES_DISPLAY_REQUIRED
    return ""
