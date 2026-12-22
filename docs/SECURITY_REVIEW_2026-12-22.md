# Security review: this week's additions (2026-12-22)

Branch `phase1/agent-loop`. Scope: school browser, pre-started tool workers, streaming, ntfy, secret
scanners, the owner-only change gate, git history and dependencies.

## Fixed in this review

1. **School tools could reach MCP clients (Claude Code).** The tools server builds its tools through
   `create_brain`, and the school registration read the owner's settings directly instead of the
   settings it was given. With school sites on, any Claude Code session could have read school mail
   and grades through read-only tools that run without an IRIS prompt (and the benchmark could not
   turn school sites off). Now the switch is part of `ChatConfig.school` (from the given settings), and
   `iris/mcp_server.py` builds with `school=()`. Tests: `tests/test_school.py::RegistrationTests`.
2. **A key-shaped string in a test fixture** (found by GitHub push protection before it reached the
   remote): replaced with a placeholder filled at test time; the unpushed commit was amended. No bypass.

## Checked and holding

- **School browser**: HTTPS-only allowlist with exact host or dot-suffix matching
  (`moodle.concordia.ca.evil.test` is blocked); sign-in pages are handed to the owner; any other page
  is blanked and the session ends. Read-only is enforced in code: `_Session.evaluate` runs only the
  fixed scripts in `READ_ONLY_SCRIPTS`, and IRIS sends no input, click or form events. The profile is
  separate from the owner's browsers (`IRIS_SCHOOL_PROFILE`, git-ignored `.local`). The DevTools port
  binds 127.0.0.1 and the browser is closed after each read (verified live: port gone).
- **Pre-started tool workers**: one fresh process per call, never reused; a worker started under
  different environment, working folder or import path is discarded; off outside the desktop app;
  idle workers end when the window closes or after 10 minutes. Existing cancellation and timeout
  tests pass.
- **Streaming**: only model text is streamed, only to the authenticated `/api/chat/partial`; text
  written before a tool call is withdrawn as soon as the call starts; in automatic mode a sentence
  with an unverified completion claim stops the stream; nothing streams after a failed tool or when
  the host replaces tool answers with its evidence summary.
- **ntfy**: one sender (`iris.call.service.ring`); message bodies come from a fixed, content-free list.
  A call link sent through ntfy is useless alone: the call server listens on 127.0.0.1 only (reached
  through Tailscale Serve) and requires the owner's Tailscale identity and the one-time token.
- **Secret scanners**: every model request passes `guard_outgoing`; mail and school page text are
  redacted before leaving their modules; ntfy bodies are guarded.
- **Owner-only change gate**: MCP record changes still need the owner's yes in the IRIS window and are
  refused without the approval bridge (`test_changes_need_the_owner_in_the_iris_window`).
- **Git history (143 commits)**: pattern scan found only synthetic test values. The owner's real
  model key, voice key and three calendar links are not in any commit (checked by value, names only
  printed).

## For the owner to decide

- **`SSLKEYLOGFILE` points to `\\.\aswMonFltProxy`**: Avast/AVG Web Shield sets it in each process so it
  can inspect HTTPS. It is not a key file on disk, but it means the antivirus can read IRIS's
  encrypted traffic, including API keys in requests. IRIS could clear it for its own process (which
  opts IRIS out of that scanning); not changed without the owner.
- **Dependency updates** (downloads, so not done unasked). Security-relevant: certifi 2026.10.19 ->
  2026.11.20 (trusted certificates), cryptography 50.0.2 -> 51.0.1, urllib3 2.8.0 -> 2.8.1,
  idna 3.20 -> 3.22, websockets 17.3 -> 17.4 (school browser), pip 26.2 -> 26.3.1. Python is 3.13.1,
  an early patch release.
- **Mail tools through MCP**: when mail accounts are added, read-only mail tools are offered to Claude
  Code sessions, protected by Claude Code's own per-call prompt (existing design). School sites are
  now excluded; mail could be excluded the same way.

## Residual risks

- While the school browser is left open for the owner's sign-in, its DevTools port is open and any
  program running as the owner could attach. It closes at the next IRIS read; sign in promptly.
- The school page readers are tested on synthetic pages; check them on real pages after the first
  sign-in.
