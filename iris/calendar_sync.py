"""Keep a local copy of a calendar published as a private iCal link (Google, Outlook, iCloud).

The owner pastes the calendar's private address ("Secret address in iCal format" in Google
Calendar settings) into IRIS settings as IRIS_CALENDAR_ICS_URL. That link is a credential: anyone
holding it can read the calendar, so it is never printed, logged or put in errors.

Sync downloads the feed over HTTPS and writes a slimmed copy to `.local/calendar/subscribed.ics`:
only events from 30 days ago to one year ahead plus recurring events, and only the properties
IRIS uses (title, times, repeat rules, location). Descriptions, attendees, links and conference
details are dropped: less personal data on disk, and meeting passcodes cannot block the reader.
The existing read-only calendar tool then reads that local file; it never touches the network.

Up to five calendars: calendar 1 is IRIS_CALENDAR_ICS_URL, calendars 2-5 IRIS_CALENDAR_ICS_URL_2..5.
They are merged into the one local copy.

Usage:  .venv\\Scripts\\python.exe -m iris.calendar_sync                 (one sync, prints counts only)
        .venv\\Scripts\\python.exe -m iris.calendar_sync --set-link 2    (add or replace calendar 2)
        .venv\\Scripts\\python.exe -m iris.calendar_sync --list          (which numbers are set)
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


MAX_CALENDARS = 5


def setting_name(number: int) -> str:
    """Calendar 1 keeps the original setting name; calendars 2-5 add a suffix."""
    if not 1 <= number <= MAX_CALENDARS:
        raise ValueError(f"Calendar number must be 1 to {MAX_CALENDARS}.")
    return "IRIS_CALENDAR_ICS_URL" if number == 1 else f"IRIS_CALENDAR_ICS_URL_{number}"


def configured_links(environment) -> dict[int, str]:
    """{calendar number: link} for every saved link, in order."""
    links = {}
    for number in range(1, MAX_CALENDARS + 1):
        value = str(environment.get(setting_name(number), "") or "").strip()
        if value:
            links[number] = value
    return links


def configured_url(environment) -> str | None:
    """The first saved link (kept for callers that only need to know one is set)."""
    links = configured_links(environment)
    return next(iter(links.values()), None)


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
    from iris.security.guard import LockdownActive, ensure_not_locked
    try:
        ensure_not_locked("the calendar host")
    except LockdownActive as locked:
        raise CalendarSyncError(str(locked)) from None
    request =urllib.request.Request(_validated(url), headers={"User-Agent": "IRIS calendar sync",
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


def _lines(texts):
    """All calendars' unfolded lines, each calendar closed so blocks never run across feeds."""
    for text in texts:
        yield from _unfold(text)
        yield "END:VCALENDAR"


def slim(text: str | list[str] | tuple[str, ...], *, today: date | None = None) -> tuple[str, dict]:
    """Return one minimal calendar (several feeds merged) within the window and size limit."""
    texts = [text] if isinstance(text, str) else list(text)
    today = today or datetime.now(timezone.utc).date()
    start, end = today - timedelta(days=PAST_DAYS), today + timedelta(days=FUTURE_DAYS)
    header, timezones, events, block, kind = [], [], [], None, None
    seen_timezones: set[str] = set()
    in_alarm = False
    for line in _lines(texts):
        if line.upper() == "END:VCALENDAR":
            block = kind = None
            in_alarm = False
            continue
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
                if kind == "BEGIN:VEVENT":
                    events.append(block)
                else:  # the same time zone from two calendars is written once
                    tzid = next((item for item in block if item.upper().startswith("TZID")), "")
                    if tzid not in seen_timezones:
                        seen_timezones.add(tzid)
                        timezones.append(block)
                block = kind = None
            continue
        if (line.upper() not in ("BEGIN:VCALENDAR", "END:VCALENDAR")
                and name in ("VERSION", "PRODID", "CALSCALE", "X-WR-TIMEZONE")
                and not any(item.split(":", 1)[0].split(";", 1)[0].upper() == name for item in header)):
            header.append(line)  # first calendar's header wins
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


def sync(url: str | list[str] | tuple[str, ...], target_dir: str | os.PathLike[str] = DEFAULT_DIR, *,
         opener=None, today: date | None = None) -> dict:
    """Download every calendar, merge, slim and atomically replace the local copy.

    If any calendar fails, nothing is replaced (the previous copy stays) and the error names the
    calendar by number only, so IRIS never silently shows a schedule with a calendar missing.
    """
    urls = [url] if isinstance(url, str) else list(url)
    texts = []
    for number, link in enumerate(urls, start=1):
        try:
            raw = download(link, opener=opener)
        except CalendarSyncError as error:
            raise CalendarSyncError(f"Calendar {number}: {error}" if len(urls) > 1 else str(error)) from None
        try:
            texts.append(raw.decode("utf-8-sig"))
        except UnicodeDecodeError:
            texts.append(raw.decode("latin-1"))
    slimmed, counts = slim(texts, today=today)
    counts["calendars"] = len(urls)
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

    def __init__(self, url: str | list[str], target_dir: str | os.PathLike[str] = DEFAULT_DIR,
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
    parser = argparse.ArgumentParser(description="Sync private iCal calendar links into IRIS.")
    parser.add_argument("--set-link", nargs="?", const=1, type=int, metavar="N",
                        help=f"Paste calendar N's private link (1-{MAX_CALENDARS}, default 1; input hidden), "
                             "save it encrypted, then sync.")
    parser.add_argument("--remove-link", nargs="?", const=1, type=int, metavar="N",
                        help="Forget calendar N's link (default 1), then sync the rest.")
    parser.add_argument("--list", action="store_true", help="Show which calendar numbers have a link (never the links).")
    args = parser.parse_args(argv)
    try:
        for number in (args.set_link, args.remove_link):
            if number is not None:
                setting_name(number)
    except ValueError as error:
        print(error)
        return 1
    if args.list:
        numbers = sorted(configured_links(effective_environment()))
        print("Calendars with a saved link: " + (", ".join(map(str, numbers)) if numbers else "none"))
        return 0
    if args.remove_link is not None:
        save_updates({setting_name(args.remove_link): ""})
        print(f"Calendar {args.remove_link} link removed.")
    if args.set_link is not None:
        from getpass import getpass
        link = getpass(f"Private iCal link for calendar {args.set_link} (hidden while you paste): ").strip()
        try:
            _validated(link)
        except CalendarSyncError as error:
            print(error)
            return 1
        save_updates({setting_name(args.set_link): link})
        print(f"Calendar {args.set_link} link saved for your Windows account (encrypted). Syncing now...")
    links = configured_links(effective_environment())
    if not links:
        (DEFAULT_DIR / FILE_NAME).unlink(missing_ok=True)
        print("No calendar link configured; the local copy is deleted. "
              "Add one with: .venv\\Scripts\\python.exe -m iris.calendar_sync --set-link")
        return 0 if args.remove_link is not None else 1
    try:
        result = sync(list(links.values()))
    except CalendarSyncError as error:
        print("Calendar sync failed:", error)
        return 1
    print(f"Calendar synced ({', '.join(f'calendar {n}' for n in links)}): kept {result['events_kept']} "
          f"of {result['events_in_feed']} events (dropped {result['dropped_for_size']} distant events for size).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
