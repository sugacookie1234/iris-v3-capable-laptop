"""Keep a local copy of a calendar published as a private iCal link (Google, Outlook, iCloud).

The owner pastes the calendar's private address ("Secret address in iCal format" in Google
Calendar settings) into IRIS settings as IRIS_CALENDAR_ICS_URL. That link is a credential: anyone
holding it can read the calendar, so it is never printed, logged or put in errors.

Sync downloads the feed over HTTPS and writes a slimmed copy to `.local/calendar/subscribed.ics`:
only events from 30 days ago to one year ahead plus recurring events, and only the properties
IRIS uses (title, times, repeat rules, location). Descriptions, attendees, links and conference
details are dropped: less personal data on disk, and meeting passcodes cannot block the reader.
The existing read-only calendar tool then reads that local file; it never touches the network.

Usage:  .venv\\Scripts\\python.exe -m iris.calendar_sync      (one sync, prints counts only)
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import os
from pathlib import Path
import re
import tempfile
import threading
from urllib.parse import urlsplit
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / ".local" / "calendar"
FILE_NAME = "subscribed.ics"
MAX_DOWNLOAD = 8 * 1024 * 1024
MAX_LOCAL = 64 * 1024 - 1024        # the reader's limit (iris.calendar.MAX_BYTES) with headroom
PAST_DAYS, FUTURE_DAYS = 30, 365
SYNC_INTERVAL_S = 30 * 60
KEEP = ("BEGIN", "END", "UID", "SUMMARY", "DTSTART", "DTEND", "DURATION", "RRULE", "RDATE",
        "EXDATE", "RECURRENCE-ID", "LOCATION", "STATUS", "TRANSP", "TZID", "TZOFFSETFROM",
        "TZOFFSETTO", "TZNAME", "VERSION", "PRODID", "CALSCALE", "X-WR-TIMEZONE")


class CalendarSyncError(RuntimeError):
    """A sync failure whose message never contains the private link."""


def configured_url(environment) -> str | None:
    value = str(environment.get("IRIS_CALENDAR_ICS_URL", "") or "").strip()
    return value or None


def _validated(url: str) -> str:
    if url.lower().startswith("webcal://"):
        url = "https://" + url[len("webcal://"):]
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise CalendarSyncError("The calendar link must be an https:// or webcal:// iCal address.")
    return url


class _NoInsecureRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        if urlsplit(new_url).scheme != "https":
            raise CalendarSyncError("The calendar host redirected away from HTTPS.")
        return super().redirect_request(request, fp, code, message, headers, new_url)


def download(url: str, *, timeout: float = 20.0, opener=None) -> bytes:
    request = urllib.request.Request(_validated(url), headers={"User-Agent": "IRIS calendar sync",
                                                              "Accept": "text/calendar"})
    opener = opener or urllib.request.build_opener(_NoInsecureRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            data = response.read(MAX_DOWNLOAD + 1)
    except CalendarSyncError:
        raise
    except urllib.error.HTTPError as error:
        code = error.code
        error.close()
        raise CalendarSyncError(f"The calendar host answered HTTP {code}. Check the private link in settings.") from None
    except (urllib.error.URLError, OSError, TimeoutError):
        raise CalendarSyncError("The calendar host could not be reached.") from None
    if len(data) > MAX_DOWNLOAD:
        raise CalendarSyncError("The calendar feed is larger than 8 MB.")
    if not data.lstrip(b"\xef\xbb\xbf \r\n\t").startswith(b"BEGIN:VCALENDAR"):
        raise CalendarSyncError("The link did not return an iCal calendar.")
    return data


def _unfold(text: str) -> list[str]:
    return re.sub(r"\r?\n[ \t]", "", text).replace("\r\n", "\n").split("\n")


def _event_date(lines: list[str], name: str) -> date | None:
    for line in lines:
        if line.split(":", 1)[0].split(";", 1)[0].upper() == name:
            match = re.search(r":(\d{8})", line)
            if match:
                try:
                    return datetime.strptime(match.group(1), "%Y%m%d").date()
                except ValueError:
                    return None
    return None


def slim(text: str, *, today: date | None = None) -> tuple[str, dict]:
    """Return a minimal calendar within the window and size limit, plus counts."""
    today = today or datetime.now(timezone.utc).date()
    start, end = today - timedelta(days=PAST_DAYS), today + timedelta(days=FUTURE_DAYS)
    header, timezones, events, block, kind = [], [], [], None, None
    in_alarm = False
    for line in _unfold(text):
        if not line.strip():
            continue
        if line.upper() == "BEGIN:VALARM":  # reminders are not needed; drop the whole block
            in_alarm = True
            continue
        if in_alarm:
            in_alarm = line.upper() != "END:VALARM"
            continue
        name = line.split(":", 1)[0].split(";", 1)[0].upper()
        if name not in KEEP and not name.startswith("X-WR-"):
            continue
        if line.upper() in ("BEGIN:VEVENT", "BEGIN:VTIMEZONE"):
            block, kind = [line], line.upper()
            continue
        if block is not None:
            block.append(line)
            if line.upper() in ("END:VEVENT", "END:VTIMEZONE"):
                (events if kind == "BEGIN:VEVENT" else timezones).append(block)
                block = kind = None
            continue
        if line.upper() not in ("BEGIN:VCALENDAR", "END:VCALENDAR") and name in ("VERSION", "PRODID", "CALSCALE", "X-WR-TIMEZONE"):
            header.append(line)
    kept, scanned = [], len(events)
    for event in events:
        rrule = next((line for line in event if line.upper().startswith("RRULE")), None)
        recurring = rrule is not None
        when = _event_date(event, "RECURRENCE-ID") or _event_date(event, "DTSTART")
        if when is None:
            continue
        if recurring:
            # A series that stopped repeating before the window is history, not a current event;
            # keeping it crowded current one-off events out of the size limit (seen 2026-12-20).
            until = re.search(r"UNTIL=(\d{8})", rrule.upper())
            try:
                if until and datetime.strptime(until.group(1), "%Y%m%d").date() < start:
                    continue
            except ValueError:
                pass
            if when > end:
                continue
        if recurring or start <= when <= end:
            kept.append((abs((when - today).days) if not recurring else 0, event))
    kept.sort(key=lambda item: item[0])  # nearest first, so trimming drops the most distant events

    def render(blocks):
        lines = ["BEGIN:VCALENDAR", *(header or ["VERSION:2.0"])]
        for group in (timezones, blocks):
            for item in group:
                lines.extend(item)
        lines.append("END:VCALENDAR")
        return "\r\n".join(lines) + "\r\n"

    chosen = [event for _, event in kept][:500]
    output = render(chosen)
    while len(output.encode("utf-8")) > MAX_LOCAL and chosen:
        chosen = chosen[:max(0, int(len(chosen) * 0.9))]
        output = render(chosen)
    return output, {"events_in_feed": scanned, "events_kept": len(chosen),
                    "dropped_for_size": len(kept) - len(chosen)}


def sync(url: str, target_dir: str | os.PathLike[str] = DEFAULT_DIR, *, opener=None,
         today: date | None = None) -> dict:
    """Download, slim and atomically replace the local copy. Returns counts only."""
    raw = download(url, opener=opener)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    slimmed, counts = slim(text, today=today)
    directory = Path(target_dir)
    directory.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".calendar-", suffix=".ics", dir=directory)
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as output:
            output.write(slimmed)
        os.replace(temporary, directory / FILE_NAME)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return dict(counts, synced_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))


class CalendarSyncer:
    """Background sync at startup and every 30 minutes; failures are kept as a status message."""

    def __init__(self, url: str, target_dir: str | os.PathLike[str] = DEFAULT_DIR,
                 interval_s: float = SYNC_INTERVAL_S) -> None:
        self._url, self._dir, self._interval = url, Path(target_dir), interval_s
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.status: dict = {"state": "not synced yet"}

    def sync_now(self) -> dict:
        try:
            self.status = dict(sync(self._url, self._dir), state="ok")
        except CalendarSyncError as error:
            self.status = {"state": "error", "message": str(error)}
        except Exception as error:  # never let the private link reach a message
            self.status = {"state": "error", "message": f"Calendar sync failed ({type(error).__name__})."}
        return self.status

    def start(self) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="iris-calendar-sync", daemon=True)
            self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            self.sync_now()
            self._stop.wait(self._interval)

    def close(self) -> None:
        self._stop.set()


def main(argv=None) -> int:
    import argparse
    from iris.local_config import effective_environment, save_updates
    parser = argparse.ArgumentParser(description="Sync the private iCal calendar link into IRIS.")
    parser.add_argument("--set-link", action="store_true", help="Paste the private link (input hidden), save it encrypted, then sync.")
    parser.add_argument("--remove-link", action="store_true", help="Forget the saved link and delete the local copy.")
    args = parser.parse_args(argv)
    if args.remove_link:
        save_updates({"IRIS_CALENDAR_ICS_URL": ""})
        (DEFAULT_DIR / FILE_NAME).unlink(missing_ok=True)
        print("Calendar link removed and the local copy deleted.")
        return 0
    if args.set_link:
        from getpass import getpass
        link = getpass("Private iCal link (hidden while you paste): ").strip()
        try:
            _validated(link)
        except CalendarSyncError as error:
            print(error)
            return 1
        save_updates({"IRIS_CALENDAR_ICS_URL": link})
        print("Link saved for your Windows account (encrypted). Syncing now...")
    url = configured_url(effective_environment())
    if not url:
        print("No calendar link configured. Add IRIS_CALENDAR_ICS_URL in IRIS settings (run setup.bat).")
        return 1
    try:
        result = sync(url)
    except CalendarSyncError as error:
        print("Calendar sync failed:", error)
        return 1
    print(f"Calendar synced: kept {result['events_kept']} of {result['events_in_feed']} events "
          f"(dropped {result['dropped_for_size']} distant events for size).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
