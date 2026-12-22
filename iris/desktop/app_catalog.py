"""Installed apps IRIS may open, and the owner's own app list (apps.json).

- The catalogue is Windows' own Start-apps list (Get-StartApps: classic and Store apps), read-only.
- An app is launched only as `explorer.exe shell:AppsFolder\\<AppID>`: one fixed Windows program,
  an ID taken from that list, no shell and no arguments of IRIS's or the model's choosing.
- System tools that run commands or change the machine (terminals, PowerShell, Registry Editor,
  uninstallers, management consoles, script files) are never opened this way: a voice request
  can come from anyone in the room.
- The first launch of an app asks the owner; a yes adds it to `apps.json` (plain JSON the owner can
  edit), and later launches of listed apps run without asking (standing approval, like the
  organiser's). Removing an entry withdraws it.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time

MAX_APPS = 200
BLOCKED_NAMES = re.compile(
    r"powershell|command prompt|\bcmd\b|terminal|console|regedit|registry|uninstall|remove |"
    r"task scheduler|group policy|services|computer management|disk management|device manager|"
    r"system configuration|windows tools|administrative|recovery|odbc|iscsi|resource monitor|"
    r"event viewer|performance monitor|component services|local security|print management|"
    r"windows defender firewall|run\b|"
    # interpreters and shells are command lines too
    r"^python \d|python \d[\d.]* \((?:32|64)|\bidle\b|node\.?js|\bwsl\b|ubuntu|debian|kali|\bbash\b|"
    r"git (?:cmd|bash)|developer (?:command|powershell)|native tools", re.I)
BLOCKED_TARGETS = re.compile(r"\.(?:bat|cmd|ps1|psm1|vbs|vbe|js|jse|wsf|wsh|msc|reg|scr|hta|lnk)$|"
                             r"(?:^|\\)(?:pythonw?|py|node|bash|wsl|cmd|powershell|pwsh|wscript|cscript|"
                             r"mshta|regedit|rundll32)\.exe$", re.I)
_SAFE_ID = re.compile(r"[\w .:\\/!{}()+&,'~-]{1,400}")

_cache = {"at": 0.0, "apps": ()}
_lock = threading.Lock()


def _allowed(name: str, app_id: str) -> bool:
    return (bool(_SAFE_ID.fullmatch(app_id)) and not BLOCKED_NAMES.search(name)
            and not BLOCKED_TARGETS.search(app_id.strip()) and '"' not in app_id and "\n" not in app_id)


def _start_apps(runner=subprocess.run) -> tuple[dict, ...]:
    """Windows' Start-apps list (names and AppIDs); nothing is executed except the listing."""
    if os.name != "nt":
        return ()
    completed = runner(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                        "Get-StartApps | Select-Object Name, AppID | ConvertTo-Json -Compress"],
                       capture_output=True, text=True, timeout=20,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        rows = json.loads(completed.stdout or "[]")
    except ValueError:
        return ()
    rows = rows if isinstance(rows, list) else [rows]
    apps = []
    for row in rows[:1000]:
        name, app_id = str(row.get("Name") or "").strip(), str(row.get("AppID") or "").strip()
        if name and app_id and len(name) <= 120 and _allowed(name, app_id):
            apps.append({"name": name, "app_id": app_id})
    return tuple(apps)


def installed(*, runner=subprocess.run, now=time.monotonic) -> tuple[dict, ...]:
    with _lock:
        if now() - _cache["at"] > 600 or not _cache["apps"]:
            _cache.update(at=now(), apps=_start_apps(runner))
        return _cache["apps"]


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9+]+", " ", text.casefold()).strip()


def match(query: str, apps) -> list[dict]:
    """Apps matching a spoken name: exact name first, then a unique start-of-name or whole-word match."""
    wanted = _key(re.sub(r"^(?:the|my)\s+|\s+(?:app|application|for me|please)$", "", query.strip(), flags=re.I))
    if not wanted or len(wanted) > 60:
        return []
    exact = [a for a in apps if _key(a["name"]) == wanted]
    if exact:
        return exact[:1]
    starts = [a for a in apps if _key(a["name"]).startswith(wanted + " ") or _key(a["name"]) == wanted]
    if starts:
        return starts
    words = [a for a in apps if re.search(rf"\b{re.escape(wanted)}\b", _key(a["name"]))]
    return words


class OwnerApps:
    """The owner's list in apps.json: {"apps": [{"name": ..., "app_id": ...}]}."""

    def __init__(self, data_dir):
        self.path = Path(data_dir) / "apps.json"

    def list(self) -> list[dict]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        items = data.get("apps", []) if isinstance(data, dict) else []
        return [{"name": str(i["name"]), "app_id": str(i["app_id"])} for i in items[:MAX_APPS]
                if isinstance(i, dict) and isinstance(i.get("name"), str) and isinstance(i.get("app_id"), str)
                and _allowed(i["name"], i["app_id"])]

    def add(self, app: dict) -> None:
        items = [i for i in self.list() if i["app_id"] != app["app_id"]]
        items.append({"name": app["name"], "app_id": app["app_id"]})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"apps": items[-MAX_APPS:]}, indent=2), encoding="utf-8")

    def remove(self, name: str) -> bool:
        items = self.list()
        kept = [i for i in items if _key(i["name"]) != _key(name)]
        if len(kept) == len(items):
            return False
        self.path.write_text(json.dumps({"apps": kept}, indent=2), encoding="utf-8")
        return True

    def has(self, app: dict) -> bool:
        return any(i["app_id"] == app["app_id"] for i in self.list())


def launch(app: dict, *, popen=subprocess.Popen) -> None:
    """Open one app by its Windows AppID through explorer.exe (no shell, no other arguments)."""
    from iris.security.guard import ensure_not_locked
    ensure_not_locked(f"opening {app['name']}")
    if not _allowed(app["name"], app["app_id"]):
        raise ValueError("That app cannot be opened by IRIS.")
    windows = Path(os.environ.get("SystemRoot") or r"C:\Windows")
    popen([str(windows / "explorer.exe"), "shell:AppsFolder\\" + app["app_id"]], shell=False, close_fds=True)
