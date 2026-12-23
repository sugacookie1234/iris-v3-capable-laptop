"""Open the owner's documents and websites by name ("open my essay", "open Moodle").

Documents: found by name in a few folders (IRIS_OPEN_FOLDERS, default Documents, Desktop, Downloads
and the Obsidian vault), skipping hidden and system folders; opened in their normal app. Only
document, image, audio and video types: programs, scripts, shortcuts and macro-enabled Office files
are never opened.

Websites: plain https/http addresses only. The first visit to a site asks the owner; a yes adds it to
sites.json (plain JSON the owner can edit). The school sites IRIS knows are listed from the start.
Lockdown blocks both.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

DOCUMENT_TYPES = {
    ".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".xls", ".xlsx", ".ods", ".csv", ".ppt", ".pptx",
    ".odp", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".heic", ".mp3", ".wav", ".m4a", ".flac",
    ".mp4", ".mov", ".mkv", ".webm", ".epub"}
SKIP_FOLDERS = {"appdata", "node_modules", "$recycle.bin", "windows", "program files", "program files (x86)",
                "__pycache__", ".git", ".venv", "venv", "site-packages", ".local"}
WEB_ENDINGS = {"com", "org", "net", "ca", "io", "edu", "gov", "dev", "app", "co", "uk", "us", "fr", "de", "ai", "tv",
               "me", "info", "biz", "news", "gg", "ly", "fm", "so", "to", "xyz", "site", "online", "tech", "eu",
               "au", "nz", "in", "jp", "vn", "mx", "es", "it", "nl", "be", "ch", "se", "no", "dk", "fi", "ie", "qc"}
MAX_FOLDERS = 600
MAX_MATCHES = 6


def folders(settings, vault=None) -> list[Path]:
    configured = str(settings.get("IRIS_OPEN_FOLDERS", "") or "")
    if configured:
        candidates = [Path(p.strip()).expanduser() for p in configured.split(";") if p.strip()]
    else:
        home = Path.home()
        candidates = [home / "Documents", home / "Desktop", home / "Downloads", home / "OneDrive" / "Documents"]
        if vault:
            candidates.append(Path(vault).expanduser())
    seen, result = set(), []
    for folder in candidates:
        try:
            resolved = folder.resolve()
        except OSError:
            continue
        if resolved.is_dir() and resolved not in seen:
            seen.add(resolved)
            result.append(resolved)
    return result


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.casefold()) if w not in {"my", "the", "a", "an", "file", "document"}]


def find_documents(name: str, roots) -> list[Path]:
    """Documents whose file name contains every word of the request, newest first."""
    wanted = _words(name)
    if not wanted:
        return []
    found, scanned = [], 0
    queue = list(roots)
    while queue and scanned < MAX_FOLDERS:
        folder = queue.pop(0)
        scanned += 1
        try:
            entries = list(os.scandir(folder))
        except OSError:
            continue
        for entry in entries:
            lowered = entry.name.casefold()
            if lowered.startswith((".", "~$")):
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    if lowered not in SKIP_FOLDERS:
                        queue.append(Path(entry.path))
                elif entry.is_file(follow_symlinks=False) and Path(lowered).suffix in DOCUMENT_TYPES:
                    stem = " ".join(_words(Path(entry.name).stem))
                    if all(word in stem for word in wanted):
                        found.append((entry.stat().st_mtime, Path(entry.path)))
            except OSError:
                continue
    found.sort(reverse=True)
    return [path for _, path in found[:MAX_MATCHES]]


def open_document(path: Path, *, opener=None) -> None:
    from iris.security.guard import ensure_not_locked
    ensure_not_locked(f"opening {path.name}")
    if path.suffix.casefold() not in DOCUMENT_TYPES or not path.is_file():
        raise ValueError("IRIS only opens documents, pictures, audio and video.")
    (opener or os.startfile)(str(path))


# --- websites ------------------------------------------------------------------------------------

def site_url(text: str) -> str | None:
    """A safe https/http address from 'youtube.com', 'https://moodle.concordia.ca/...', else None."""
    candidate = text.strip().strip(".,!?").strip()
    if not re.match(r"^https?://", candidate, re.I):
        match = re.fullmatch(r"((?:[a-z0-9-]+\.)+([a-z]{2,}))(?:/[^\s]*)?", candidate, re.I)
        # A known web ending only: "cmd.exe" or "notes.txt" must never become a website.
        if not match or match.group(2).lower() not in WEB_ENDINGS:
            return None
        candidate = "https://" + candidate
    parts = urlsplit(candidate)
    if parts.scheme not in ("https", "http") or not parts.hostname or parts.username or parts.password \
            or any(c in candidate for c in ' "<>\\') or len(candidate) > 300:
        return None
    return candidate


class OwnerSites:
    """sites.json: {"sites": [{"name": ..., "url": ...}]}; the school sites are known from the start."""

    def __init__(self, data_dir):
        self.path = Path(data_dir) / "sites.json"

    def list(self) -> list[dict]:
        from iris.school.guard import SITES
        builtin = [{"name": "Moodle", "url": "https://moodle.concordia.ca/"},
                   {"name": "Outlook", "url": SITES["outlook"]},
                   {"name": "Student Centre", "url": "https://campus.concordia.ca/"}]
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            own = [{"name": str(s["name"]), "url": str(s["url"])} for s in data.get("sites", [])[:200]
                   if isinstance(s, dict) and site_url(str(s.get("url", ""))) == str(s.get("url"))]
        except (OSError, ValueError, KeyError, AttributeError):
            own = []
        return own + builtin

    def match(self, spoken: str) -> dict | None:
        wanted = " ".join(_words(re.sub(r"\b(?:website|site|page|web ?page)\b", "", spoken, flags=re.I)))
        for site in self.list():
            host = (urlsplit(site["url"]).hostname or "").casefold()
            if wanted and (wanted == " ".join(_words(site["name"])) or wanted == host or host == "www." + wanted
                           or wanted.replace(" ", "") == host.split(".")[-2 if host.count(".") else 0]):
                return site
        return None

    def known(self, url: str) -> bool:
        host = urlsplit(url).hostname
        return any(urlsplit(s["url"]).hostname == host for s in self.list())

    def add(self, name: str, url: str) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            own = list(data.get("sites", []))
        except (OSError, ValueError, AttributeError):
            own = []
        own = [s for s in own if isinstance(s, dict) and urlsplit(str(s.get("url"))).hostname != urlsplit(url).hostname]
        own.append({"name": name, "url": url})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"sites": own[-200:]}, indent=2), encoding="utf-8")


def open_site(url: str, *, opener=None) -> None:
    from iris.security.guard import ensure_not_locked
    ensure_not_locked("opening a website")
    if site_url(url) != url:
        raise ValueError("IRIS only opens plain web addresses.")
    import webbrowser
    (opener or webbrowser.open)(url)
