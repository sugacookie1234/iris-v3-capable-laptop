# IRIS calls you (free)

IRIS rings the owner's phone and holds a spoken conversation, at no cost. It does not use the
phone network (that always costs money: see `docs/PHONE.md` for the Twilio bridge); it uses two
free apps instead.

## How a call works

1. **Ring**: IRIS sends an urgent push through **ntfy** to a private topic only the owner's phone
   subscribes to. On urgent priority the phone rings loudly (and, if allowed, through Do Not
   Disturb). The alert says only "IRIS is calling. Tap to answer.": never the reason, because the
   ntfy server can read alerts.
2. **Answer**: the alert opens a call page on the laptop through **Tailscale Serve**, a private,
   encrypted network between the owner's own devices. The call server listens on `127.0.0.1:8768`
   only; nothing is exposed to the public internet.
3. **Talk**: IRIS says why it called, then you hold the button to speak. Local Whisper transcribes
   on the laptop, IRIS's isolated phone assistant answers, and the reply plays in the Fish voice
   (or the phone's own voice without Fish). Say "goodbye" or tap Hang up to end.

Unanswered after 2 minutes, the phone gets a quieter "Missed call from IRIS" alert.

## Who can answer

All of these must hold, or the page is "Not found":
- the one-time link (unguessable, single call, dead after 2 minutes unanswered or 15 minutes of call);
- the request arrives through Tailscale with the owner's signed-in login (`Tailscale-User-Login`);
- the address is the laptop's Tailscale name.
Posts also need a custom header, so another website cannot drive the call.

## What IRIS can do on a call

Conversation only, by design, because a phone can be in someone else's hands: no files, email,
tasks, calendar, memories or computer control, and no paid web search. IRIS says first why it
called (for example "Sir, your professor replied about the extension."), and that is the only
personal information it volunteers. The call transcript is kept in memory and discarded when the
call ends; `.local/calls.jsonl` records only time, answered or not, and number of exchanges.

## Setting it up (owner, about 10 minutes)

1. Install **ntfy** (Android/iOS) and **Tailscale** on the phone; install **Tailscale** on the laptop
   and sign both in to the same account.
2. On the laptop, once: `tailscale serve --bg http://127.0.0.1:8768`
3. `.venv\Scripts\python.exe -m iris.call setup`: it creates your private ntfy topic (subscribe to it
   in the ntfy app), then asks for the laptop's `https://….ts.net` address and your Tailscale login.
4. Test: `.venv\Scripts\python.exe -m iris.call ring --reason "Testing, sir."` or tell IRIS "call me".

The laptop must be on, awake and online (Tailscale running) for IRIS to call.

## Code and tests

`iris/call/service.py` (ring, call server, page, `place_call`), `iris/call/__main__.py` (setup, ring,
status), "call me" in `iris/desktop/commands.py`. `tests/test_call.py`: config validation, urgent
ring with no personal data, no ring during lockdown, wrong link / login / host refused, header
required on posts, a full call (answer, Fish audio, turn through the isolated assistant without web
search, goodbye ends it), hang-up and expiry, missed-call alert and content-free log. The page
script passes `node --check`. Not yet tried on a real phone.
