"""Free-only rule: nothing that costs money, or might, is requested without the owner's bounded approval.

Every provider call passes through ProviderUsage.reserve(), which asks here before any network
activity. Free work is allowed. Metered and unknown work is refused unless the owner approved that one
kind of work for a number of requests and a period. An approval bounds requests, not the bill: the
provider sets the price, and IRIS cannot promise one. There is no setting that turns the rule off.
"""
from __future__ import annotations

import re
import time
from urllib.parse import urlsplit

FREE, METERED, UNKNOWN = "free", "metered", "unknown"
MAX_CALLS, MAX_DAYS = 500, 31
# What the owner sees for each kind of paid work, and the words that name it in "allow ...".
OPERATIONS = {
    "research": ("Web research", "search"),
    "model": ("The AI model", "model"),
    "fish_asr": ("Cloud speech recognition", "speech recognition"),
    "fish_tts": ("The cloud voice", "voice"),
    "twilio_sms": ("Text messages", "text messages"),
    "twilio_call": ("Phone calls", "phone calls"),
    "diagnostic": ("The connection check", "connection check"),
}
_ALLOW = re.compile(
    r"(?:please )?allow (?P<calls>\d{1,4}) (?:paid|metered) (?P<what>(?:web )?search(?:es)?|(?:cloud )?speech recognitions?"
    r"|(?:cloud )?voice repl(?:y|ies)|text messages?|phone calls?|model (?:calls?|requests?))"
    r"(?: (?:for (?P<days>\d{1,2}) days?|(?P<today>today)))?[.!]?", re.I)
_STOP = re.compile(r"(?:please )?(?:stop|cancel|revoke) (?:all )?paid (?:requests|services|searches|approvals)[.!]?", re.I)


def host(url: str) -> str:
    return (urlsplit(str(url or "")).hostname or "").lower()


def model_cost(base_url: str, model: str, free_hosts=()) -> str:
    """What the endpoint and model name establish on their own; nothing is asked over the network."""
    name = host(base_url)
    if name in ("127.0.0.1", "localhost", "::1"):
        return FREE  # runs on this laptop
    if name == "openrouter.ai":
        return FREE if str(model).endswith(":free") else METERED
    return FREE if name and name in free_hosts else UNKNOWN


def speech_cost(model: str) -> str:
    return FREE if str(model).endswith("-free") else METERED


def free_hosts(settings) -> tuple[str, ...]:
    """Providers whose plan the owner has confirmed is free (IRIS_FREE_PROVIDERS, comma-separated hosts)."""
    raw = str((settings or {}).get("IRIS_FREE_PROVIDERS", "") or "")
    return tuple(part.strip().lower() for part in raw.split(",") if part.strip())


def refusal(category: str, cost: str) -> str:
    name, words = OPERATIONS[category]
    verb = "are" if name.endswith("s") else "is"
    why = "this provider charges for it" if cost == METERED else "I can't confirm that this provider is free"
    if category == "research":
        why = "this provider may charge for search"
    return (f"{name} {verb} unavailable under the current free-only policy because {why}. I haven't made a request. "
            f"To permit a few, say \"allow 5 paid {_plural(words)} today\".")


def _plural(words: str) -> str:
    return {"search": "searches", "model": "model requests", "speech recognition": "speech recognitions",
            "voice": "voice replies"}.get(words, words)


def parse_request(text: str):
    """The owner's typed or spoken "allow 5 paid searches today" -> (category, calls, days), "stop", or None."""
    text = " ".join(str(text or "").split())
    if _STOP.fullmatch(text):
        return "stop"
    match = _ALLOW.fullmatch(text)
    if not match:
        return None
    what = match["what"].lower()
    category = ("research" if "search" in what else "fish_asr" if "recognition" in what else "fish_tts" if "voice" in what
                else "twilio_sms" if "text" in what else "twilio_call" if "phone" in what else "model")
    calls, days = int(match["calls"]), int(match["days"] or 1)
    if not 1 <= calls <= MAX_CALLS or not 1 <= days <= MAX_DAYS:
        raise ValueError(f"An approval can cover 1 to {MAX_CALLS} requests for up to {MAX_DAYS} days.")
    return category, calls, days


def question(category: str, calls: int, days: int) -> str:
    name, words = OPERATIONS[category]
    return (f"Allow up to {calls} paid {_plural(words) if calls != 1 else words} in the next "
            f"{'24 hours' if days == 1 else f'{days} days'}?\n\nThe provider sets the price and may charge for a request "
            "that fails. I will stop at that number or when the time runs out.")


def create_table(db) -> None:
    db.execute("CREATE TABLE IF NOT EXISTS spending_approvals (id INTEGER PRIMARY KEY, category TEXT NOT NULL, "
               "calls INTEGER NOT NULL, used INTEGER NOT NULL, created REAL NOT NULL, expires REAL NOT NULL)")


def spend(db, category: str, now: float) -> bool:
    """Take one request from a live approval, inside the caller's transaction."""
    create_table(db)
    return db.execute("UPDATE spending_approvals SET used=used+1 WHERE id=(SELECT id FROM spending_approvals "
                      "WHERE category=? AND used<calls AND created<=? AND expires>? ORDER BY expires LIMIT 1)",
                      (category, now, now)).rowcount == 1


def allow(usage, category: str, calls: int, days: int = 1) -> None:
    """Record the owner's own approval. Never call this on a model's or a document's word."""
    if category not in OPERATIONS or not 1 <= calls <= MAX_CALLS or not 1 <= days <= MAX_DAYS:
        raise ValueError("Unknown or unbounded spending approval.")
    now = usage.clock()
    with usage.connection() as db:
        create_table(db)
        db.execute("DELETE FROM spending_approvals WHERE category=? OR expires<=?", (category, now))  # replaces, never stacks
        db.execute("INSERT INTO spending_approvals (category,calls,used,created,expires) VALUES (?,?,0,?,?)",
                   (category, calls, now, now + days * 86400))


def revoke(usage) -> int:
    with usage.connection() as db:
        create_table(db)
        return db.execute("DELETE FROM spending_approvals").rowcount


def approvals(usage) -> list[dict]:
    now = usage.clock()
    with usage.connection() as db:
        create_table(db)
        rows = db.execute("SELECT category,calls,used,expires FROM spending_approvals WHERE used<calls AND expires>? "
                          "ORDER BY expires", (now,)).fetchall()
    return [{"category": c, "name": OPERATIONS[c][0], "left": calls - used, "calls": calls,
             "until": time.strftime("%Y-%m-%d %H:%M", time.localtime(until))} for c, calls, used, until in rows if c in OPERATIONS]
