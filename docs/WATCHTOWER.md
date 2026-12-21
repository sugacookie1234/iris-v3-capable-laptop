# Watchtower v1: awaited replies

"IRIS, watch for a reply from Dr Lee and call me when it comes."

IRIS saves a watch (after the owner approves it), checks the owner's email every 10 minutes while
IRIS runs, and when a new message from that sender arrives it calls the owner (see `CALLS.md`) and
says what arrived once answered. Acceptance target M5: one real new update, no duplicates, quiet
hours.

## Rules

- **No old mail**: the first check only records what is already in the inbox.
- **Exactly once**: each message produces one event, even across IRIS restarts (seen message ids
  and a unique event per message are stored in `.local/monitors.sqlite3`).
- **Quiet hours** 23:00-07:00 (owner's time zone): a call becomes a quiet notice; the event waits
  for "what's new?" or the morning.
- **Self-limiting**: a watch stops after its first match unless told to keep going, expires after
  30 days, and at most 20 are active.
- **Read-only**: mail is searched read-only (nothing marked read). The watch is created in the first
  step, before any email is read, so email text cannot create or change a watch.
- **Lockdown** stops all checks immediately.
- **Alerts carry no personal data**: the ntfy alert says only that IRIS is calling or has an update;
  the details are spoken on the private call page or shown on the desktop.

## Use

- "Watch for a reply from Dr Lee (about the extension) and call me" → `watch_create` (approval).
- "Let me know when the registrar emails" → alert `notice` if the owner prefers.
- "What are you watching?" → `watch_list`; "stop watching for Dr Lee" → `watch_stop` (approval).
- "What's new?" → unread watch events, spoken and shown.

Needs at least one email account (`python -m iris.mail --set-account 1`); calls need
`python -m iris.call setup`. Without calling set up, events wait for "what's new?".

## Code and tests

`iris/watch.py` (store, checker, background thread, tools); mail search gained a `sender` filter
(Gmail `from:`, IMAP `FROM`). `tests/test_watch.py`: baseline never alerts, one alert per new reply,
stop after first match, keep-going with no repeats across a restart, quiet hours, lockdown, expiry
and validation, "what's new", draft-first style ordering (`watch_create` alone in step 1), watch
tools gated by request words, handlers usable in tool processes. Not yet run against a real inbox.
