# IRIS: purpose and goals for the night of 24 December 2026

Set by the coordinator session from the owner's approved plan and the 24 December audit.

**Purpose.** IRIS is the owner's own JARVIS-style assistant: they talk to it, it understands, it
does the job on their laptop and says what it did, and it never does anything risky without asking.

A goal is done only when its tests pass, it is committed and pushed to `phase1/agent-loop`, and it
is recorded here and in the capability tracker. One commit per finished piece, then a 3-line report.
After 30 minutes stuck: write down why and move on.

| # | Goal | Done when | Status (21:10 ET) |
|---|------|-----------|-------------------|
| 1 | SAFE: close the MCP gap | a change after reading outside text is blocked or needs approval, with a trick test | Under way: every MCP change already needs the owner's yes; a caution now marks changes after free-text reads (1178172). Still to add: a test with a real planted note |
| 2 | RELIABLE: flaky timing tests | full suite passes 5 times in a row, or the proven cause is written down | Under way: localhost client timeouts 2-3 s raised to 15 s (saved, not committed). New: `test_phone_server` content-length test errors about 1 run in 10, even alone |
| 3 | PROVEN: try in the running app | multi-step tasks, early speech, Space interrupt, nudges tried live, or a 5-minute owner test list | Not started |
| 4 | FASTER: ordinary chat | before/after medians on the same questions, answers no worse | Partly: calendar/tasks/weather early speech (1.34 s vs 2.29 s, df43534); "what do I have today?" via the briefing, first sentence 3.1 s to 1.3 s (saved, not committed). Plain chat not started |
| 5 | USEFUL INSIDE APPS | smallest safe control inside one app, approval on each change | Not started; app to be proposed first |
| 6 | READY FOR A YES | wake word, job queue and timed briefings ready apart from downloads, accounts and sign-ins | Not started |

Limits: free models only, main untouched, no passwords or codes, school sites read-only on the
allowlist, no download or shutdown without the owner's direct yes in this chat, Avast and
SSLKEYLOGFILE left alone.

Unfinished on disk at 21:10 ET (not committed until the suite passes): raised test timeouts in 11
test files; `MY_DAY`/`OTHER_DAY` briefing route in `iris/brain/engine.py` and its test; tracker
entries for both.

## Stopped at the usage limit (24 Dec, late)

Saved on disk, NOT committed (a full suite run was in progress): test timeouts (11 files), 'what do I have today?' briefing route, opening without approval plus private apps and voice yes/no, wake word 'Hey Jarvis' (models in .local/wakeword, verified). Next: run the full suite; if clean, commit each piece separately, push, merge phase1/agent-loop into main (owner approved 24 Dec), restart IRIS and try it live. Windows location: account allowed; device-wide switch needs admin (Settings > Privacy > Location > Change).
