"""Proactive calendar facts: event heads-ups, clashes across the merged calendars, the daily brief.

Pure functions over events from iris.calendar.list_events, so the reminder worker can use them
without network access and tests can use synthetic events. Every fact here is computed by IRIS;
a model may only add one labelled "suggested focus" line on top (see ReminderService).
"""
from __future__ import annotations

from datetime import datetime
import re

MAX_LISTED = 6


def timed(events: list[dict]) -> list[dict]:
    """Events with a real time span: all-day entries overlap everything, so they never clash."""
    return [event for event in events if not event.get("all_day")]


def _key(event: dict) -> tuple:
    return (event["title"].strip().casefold(), event["start"], event["end"])


def unique(events: list[dict]) -> list[dict]:
    """The same event in two calendars (a shared or copied entry) counts once."""
    seen, kept = set(), []
    for event in events:
        if _key(event) not in seen:
            seen.add(_key(event))
            kept.append(event)
    return kept


def clashes(events: list[dict]) -> list[tuple[dict, dict]]:
    """Pairs of different timed events that overlap, earliest first."""
    ordered = sorted(unique(timed(events)), key=lambda e: (e["start"], e["end"], e["title"]))
    found = []
    for index, first in enumerate(ordered):
        first_end = datetime.fromisoformat(first["end"])
        for second in ordered[index + 1:]:
            if datetime.fromisoformat(second["start"]) >= first_end:
                break
            if datetime.fromisoformat(second["end"]) > datetime.fromisoformat(second["start"]):
                found.append((first, second))
    return found


def _clock(event: dict, zone) -> str:
    return datetime.fromisoformat(event["start"]).astimezone(zone).strftime("%H:%M")


def _day(event: dict, zone) -> str:
    return datetime.fromisoformat(event["start"]).astimezone(zone).strftime("%a %d %b")


def event_message(event: dict, overlapping: list[dict], zone, now: datetime) -> str:
    minutes = max(0, round((datetime.fromisoformat(event["start"]) - now).total_seconds() / 60))
    when = "now" if minutes == 0 else f"in {minutes} minute{'s' if minutes != 1 else ''}"
    text = f"Heads-up, sir: {event['title']} starts {when}, at {_clock(event, zone)}"
    if event.get("location"):
        text += f", {event['location']}"
    text += "."
    if overlapping:
        text += " It overlaps " + ", ".join(f"{o['title']} ({_clock(o, zone)})" for o in overlapping[:2]) + "."
    return text


def overlapping(event: dict, pairs: list[tuple[dict, dict]]) -> list[dict]:
    key = _key(event)
    return [b if _key(a) == key else a for a, b in pairs if key in (_key(a), _key(b))]


def brief_text(today: list[dict], deadlines: list[dict], week_pairs: list[tuple[dict, dict]], zone,
               now: datetime, focus: str | None = None) -> str:
    """A short spoken morning brief: facts first, then one suggestion."""
    local = now.astimezone(zone)
    greeting = "Good morning, sir." if local.hour < 12 else ("Good afternoon, sir." if local.hour < 18 else "Good evening, sir.")
    parts = [greeting]
    events = sorted(unique(today), key=lambda e: e["start"])
    timed_today = [e for e in timed(events) if datetime.fromisoformat(e["end"]) > now]
    if timed_today:
        listed = ", ".join(f"{_clock(e, zone)} {e['title']}" for e in timed_today[:MAX_LISTED])
        more = len(timed_today) - MAX_LISTED
        parts.append(f"Still today: {listed}" + (f", and {more} more." if more > 0 else "."))
    else:
        parts.append("Nothing else is on your calendar today.")
    overdue = [d for d in deadlines if d.get("status") == "overdue"]
    due_today = [d for d in deadlines if d.get("status") == "due_today"]
    if overdue:
        parts.append("Overdue: " + ", ".join(d["title"] for d in overdue[:3]) + ".")
    if due_today:
        parts.append("Due today: " + ", ".join(
            f"{d['title']} ({datetime.fromisoformat(d['due_at']).astimezone(zone):%H:%M})" for d in due_today[:3]) + ".")
    if week_pairs:
        first, second = week_pairs[0]
        clash = f"{_day(first, zone)} {_clock(first, zone)}: {first['title']} overlaps {second['title']}"
        parts.append(f"Clash ahead: {clash}" + (f", plus {len(week_pairs) - 1} more." if len(week_pairs) > 1 else "."))
    if focus:
        focus = re.sub(r"^(?:suggested\s+)?focus(?:\s+on)?\s*:?\s*", "", focus.strip(), flags=re.I) or focus.strip()
        parts.append("Suggested focus: " + focus[0].upper() + focus[1:].rstrip(".") + ".")
    else:
        target = (overdue or due_today or [None])[0]
        if target is not None:
            nxt = timed_today[0] if timed_today else None
            parts.append(f"Suggested focus: {target['title']}"
                         + (f", before {nxt['title']} at {_clock(nxt, zone)}." if nxt else "."))
        elif week_pairs:
            first, second = week_pairs[0]
            parts.append(f"Suggested focus: sort out the clash between {first['title']} and {second['title']}.")
    return " ".join(parts)


def brief_facts(today: list[dict], deadlines: list[dict], week_pairs) -> str:
    """The plain facts a model may use to suggest one focus (titles and times only)."""
    lines = [f"- {e['title']} {e['start_local'][11:16]}" for e in timed(unique(today))[:12]]
    lines += [f"- task {d['title']} ({d['status']})" for d in deadlines[:8]]
    lines += [f"- clash {a['title']} / {b['title']}" for a, b in week_pairs[:3]]
    return "\n".join(lines)
