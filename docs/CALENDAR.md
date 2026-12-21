# Calendar via a private iCal link (Phase 2, step 1)

Author: Claude (see [AUTHORSHIP.md](AUTHORSHIP.md)). 2026-12-20.

## What it does

IRIS reads your Google, Outlook or iCloud calendar through the calendar's **private iCal
address**: read-only, no sign-in flow, no OAuth app, no new packages.

1. [iris/calendar_sync.py](../iris/calendar_sync.py) downloads the feed over HTTPS at startup and
   every 30 minutes (desktop app and the Claude Code MCP server), and writes a slimmed copy to
   `.local/calendar/subscribed.ics`.
2. The existing read-only `calendar_list` tool and the daily briefing read that local file. The
   tool never touches the network.

Slimming keeps events from 30 days ago to a year ahead plus repeating events, and only the
properties IRIS uses (title, times, repeat rules, location). Descriptions, attendees, links,
conference details and reminders are dropped: less personal data on disk, and meeting passcodes
can no longer make the reader refuse the file. The nearest events are kept if the copy would
exceed the reader's 64 KiB limit.

## Setting it up (owner)

1. Google Calendar → Settings → your calendar → **Integrate calendar** → copy **Secret address in
   iCal format**. (Outlook: Publish calendar → ICS link. iCloud: Public calendar link.)
2. Run `.venv\Scripts\python.exe -m iris.calendar_sync --set-link` and paste it (hidden). It is
   saved encrypted for your Windows account as `IRIS_CALENDAR_ICS_URL` and synced immediately;
   only event counts are printed. `setup.bat` also asks for it (blank keeps, `none` removes).
3. Restart IRIS. `--remove-link` forgets the link and deletes the local copy.
4. More calendars (up to five): `--set-link 2` (then `3`, `4`, `5`) saves each calendar's own
   secret link as `IRIS_CALENDAR_ICS_URL_2` and so on. All are merged into the one local copy, so
   IRIS sees one combined schedule. `--list` shows which numbers are set (never the links);
   `--remove-link 2` removes one. If any calendar fails to download, the previous copy is kept
   and the error names the calendar by number only.

The link is a credential: anyone holding it can read the calendar. IRIS never prints, logs or
includes it in error messages; reset it in Google Calendar if it ever leaks.

## Calendar tool improvements found while testing

| Found | Fix |
|---|---|
| "What's on my calendar tomorrow?" answered "no events" 3/3 with the free model: `days` counts today, so `days: 1` meant today only and tomorrow was not expressible | `calendar_list` takes `period: tomorrow` and `date: YYYY-MM-DD`; live 3/3 correct afterwards |
| An event with `DURATION` instead of `DTEND` made the whole calendar unreadable | RFC 5545 durations (`PT1H30M`, `P1D`, `P2W`) are supported |
| A lone or doubled carriage return was rejected as a control character | treated as a line break |
| "What's on my plate?" once listed invented tasks without calling a tool | tool policy forbids listing tasks, goals, events or notes not returned by a tool this request; next runs 3/3 used tools |
| Owner's real feed (2026-12-20): 22 repeating events with `WKST=SU` (Google's Sunday week start) made the whole calendar unreadable | any `WKST` day is accepted, and multi-week intervals count weeks from that day |
| Owner's second calendar: single occurrences edited in Google/Notion (`RECURRENCE-ID`) made the whole calendar unreadable | an edited occurrence replaces the series occurrence it names; one without its series, or with `RANGE`, still fails closed |
| Same calendar: a repeating event whose first date is not one of its repeat days was rejected | allowed; only the repeat days are generated (as python-dateutil does) |
| Three calendars of daily routines: a 31-day question failed ("more than 100 occurrences") | the earliest 100 are listed with `truncated`, `total_occurrences` and a note; over 1,000 still fails closed |
| Free model on the owner's calendars: "When do I wake up on Saturday?" answered without looking | a plain schedule question (day word plus schedule word) is looked up by IRIS first (`schedule_read_call`), for the right day, before the model answers |
| Free model gave wrong weekdays ("Thu 25 December") | each event carries its weekday (`day`), and the result says what `today` is |
| Free model read a 23:00 local event from its UTC time as "4:00 AM" | the tool gives local times only, plus a plain `when` line; IRIS code needing UTC calls `list_events` |
| Same feed: the sync kept every repeating series first, including ones that ended months ago, so the size limit pushed out current one-off events | a series whose `UNTIL` is before the 30-day window, or that starts after it, is dropped |

Still by design: one event IRIS cannot read makes the whole calendar unavailable (fail closed), so a
wrong partial list is never shown. Each Google calendar has its own secret link; IRIS reads up to
five (step 4). Calendars shared by someone else may not offer a secret address; Notion's own
databases (Timetable, Assignments) have no iCal link at all.

## Verification

`tests/test_calendar_sync.py` (12 tests): slimming keeps the window and repeating events and drops
private details, size trimming, the synced copy read by `list_events` with correct local times,
webcal→https, rejection of http and non-calendar responses without echoing the link, background
status, configuration precedence, tomorrow/date periods, DURATION, doubled CRs. Full suite 1499
run, OK (4 skipped). Not yet run against the owner's real calendar (needs the owner's link).
