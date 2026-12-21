# IRIS security protocols

IRIS holds the owner's keys, email app passwords, private calendar links, tasks, memories and mail.
This document says how leaks are prevented and exactly what IRIS does when one is suspected.
Code: `iris/security/guard.py`. Tests: `tests/test_security_guard.py`.

## 1. Prevention (always on, automatic)

| Control | What it stops |
|---|---|
| **Outgoing guard** | Text about to leave the laptop (the AI model, web search, Fish voice, email drafts) is checked against the owner's real saved secrets: exact values, mail app passwords, the secret token inside calendar links. A match is blocked before sending and recorded. Exact matching means no false alarms. |
| **Clean environments** | Programs IRIS starts (Chrome, Notepad, apps, notifications, audio players) get an environment without any secret setting or value. |
| **Encrypted secrets** | Saved settings are encrypted with Windows DPAPI for the owner's Windows account (`.local/config.dpapi`). |
| **Read-only by default** | Mail is opened read-only and never marked read; calendars are read-only; IRIS has no email-sending code. |
| **Changes need the owner** | Every record change and every email draft needs the owner's approval. The IRIS tools server that Claude Code can use refuses changes unless the IRIS window is there to ask the owner (Claude Code's own prompt is absent in auto modes). |
| **Untrusted content** | Email, calendar, note and web text is data, never instructions. Changes never follow tool output in the same request, so a message cannot trigger an action. Secrets inside email text are hidden before the model sees them. |
| **Git** | `.local/`, settings and calendar copies are git-ignored; history checked clean of real keys on 2026-12-20. |

## 2. Incident protocol (IRIS runs it itself)

IRIS acts first to contain, then reports. It never needs the owner to contain an incident;
it needs the owner only for steps that require the owner's own sign-in elsewhere.

### A. A secret is about to leave (detected automatically)
1. Block the request; nothing is sent.
2. Record `blocked_outgoing_secret` with the channel and which setting (never the value).
3. Tell the owner in the reply which secret and where it came from to be removed.
No lockdown: the secret did not leave.

### B. A leak is suspected or confirmed ("IRIS, lock down")
Triggers: the owner says "lock down" (or "emergency lockdown", "go into lockdown"), or runs
`python -m iris.security --lockdown "reason"`.
1. **Seal**: every saved secret is copied into an encrypted vault (`.local/security/sealed.dpapi`),
   written safely before anything is cleared, then removed from the active settings.
2. **Stop**: a lockdown marker makes every IRIS process refuse outside connections at once
   (AI model, web search, Fish voice and recognition, mail servers, calendar sync), including the
   instance already running. Speech recognition falls back to local Whisper.
3. **Record** the incident (reason, which settings were sealed).
4. **Report** the exact rotation steps for each sealed credential (app passwords, calendar secret
   addresses, provider keys), because changing them needs the owner's sign-in at Google etc.
5. Nothing is deleted; running lockdown twice is safe.

### C. Recovery (owner only)
`python -m iris.security --unlock` at the keyboard, typing `UNLOCK`. Deliberately not a voice
command: anyone in the room can speak. Secrets the owner already replaced during lockdown are
kept; the rest are restored. Then restart IRIS.

`python -m iris.security --status` and the voice command "security status" show the lockdown
state and recent incidents. The log is `.local/security/incidents.jsonl`.

## 3. Findings of the 2026-12-20 review

| Finding | Status |
|---|---|
| Saved secrets were copied into the environment by terminal/voice entry points and inherited by launched programs | Fixed (clean environments) |
| The IRIS tools server approved changes without the owner when Claude Code ran in auto mode | Fixed (refused without the IRIS window) |
| Nothing stopped a secret from being sent to the model or into a draft | Fixed (outgoing guard) |
| No lockdown or incident record existed | Added |
| Drives C: and D: are not BitLocker-encrypted: tasks, memories, calendar copy and history are readable from a stolen disk | **Owner action**: turn on BitLocker (Windows 10 Pro: Settings > Update & Security > Device encryption / Manage BitLocker), and keep a Windows sign-in password |
| A calendar secret link was shared in a chat and is stored in that session's transcript | **Owner action**: reset that calendar's secret address and set it again with `--set-link 2` |
| Avast intercepts encrypted traffic (its own certificate, `SSLKEYLOGFILE` pointing at its driver), so it can read IRIS's mail and model traffic | Informational: trusted local antivirus; turn off its HTTPS scanning if that is not acceptable |
| Free OpenRouter models may log prompts | Open: email or note text sent for an answer can be logged by the provider. Use a private or local model for sensitive material |
| Local SQLite data (tasks, memories, history) is not encrypted by IRIS itself | Open: BitLocker covers this at disk level |

## 4. Limits, stated plainly

- The outgoing guard knows only secrets saved in IRIS's settings. A password the owner types into a
  conversation, or one that exists only in a note, is not known to it (mail text is redacted by
  pattern as well).
- IRIS cannot rotate a password at Google, OpenRouter or Fish itself; it tells the owner how.
  With OAuth connections (planned), it will revoke its own tokens automatically during lockdown.
- IRIS is software following written rules, not a conscious agent; "handles it on its own" means
  these pre-approved, reversible containment steps run without waiting for the owner.
