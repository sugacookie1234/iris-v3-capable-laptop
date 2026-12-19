# M6.6 Microsoft UFO Notepad dry-run proof

Implemented December 7, 2026; separate uncommitted changes following M6.5.

This milestone uses the actual Microsoft UFO ReceiverBasic and CommandBasic interfaces from `ufo/automator/basic.py`, pinned to `eae3c0a8d168c47cb10df0652e293e092eda1078`, under its MIT license. It is a component integration with a fresh in-memory Notepad document. It does not run the full UFO agent, launch Notepad, observe a Windows editor, or execute desktop input.

## Try the explicit workflow

1. `/ufo` reports disabled on a new runtime.
2. `/ufo enable-dry-run` asks for session-only host approval.
3. `/ufo preview "IRIS disposable Notepad proof"` shows exact text, a fresh target, proposal ID and digest.
4. Copy the exact `/ufo approve <id> <digest>` from the preview. The host asks for a second approval showing target, text and no desktop effects.
5. `/ufo disable` or `/ufo cancel` discards pending proposals. Restart also returns to disabled.

The host ToolExecutor requires a durable receipt and verifies exact before/after hashes, target identity, character count, pinned revision and strict simulation/no-desktop flags. Proposals are single-use even on denial or failure. Late enable approvals cannot reactivate a cancelled or closed session. Invalid or replacement previews invalidate the old one. Council routing cannot grant simulation authority.

## Native acceptance

The actual IRIS Windows chat and approval dialogs completed the flow on December 7. Receipt `6ab9ca64-8c61-4470-b0b4-a653a2873e65` verified output SHA-256 `51b791063f8fff7ce6781992462334b2f56896a3ee297f61131b9abde508f855`. UI explicitly stated: real Notepad observed no; desktop actions executed no; files saved no; provider calls no. The session was then disabled. Earlier interrupted attempts expired instead of granting persistent authority.

## Isolation and limitations

The child receives bounded synthetic text, a cleared environment, temporary home and `-I -S -B`. Pinned component bytes are checked against a hardcoded digest and manifest. Audit hooks reject networking, subprocesses, ctypes, writes and unrelated reads. These are defensive restrictions for reviewed Python code, not a security boundary for arbitrary hostile native plugins. No credentials, provider clients, personal app handles or unrestricted desktop authority are supplied. No model defaults change.

Observation here means host verification of simulated output; it is not independent visual observation of Notepad. Actual UI automation needs a separately reviewed disposable-process launcher, exact process/window binding, independently captured before/after state and narrowly approved action broker. That remains next work, default off.

## Validation

18 focused UFO tests cover off/default, denials, exact previews, real pinned component execution, receipts, stale/replaced proposals, malformed content, cancellation/close races, corruption, forged observations and audit failure. Combined final focused run: 76 passed. Combined full: 1,307 passed, 4 skipped; 14 desktop checks passed; CAP-34: 406/406 per arm, zero regressions. See M65-DESKTOP-ACCEPTANCE.md for test timing, failed attempts and protected-state discrepancy. GitHub-hosted CI is still unverified; nothing pushed or merged.


## December 8 hosted CI update

The historical unverified-CI statements above are superseded for published M6.5 plus the approved fixture fix: Windows checks passed at `888617c`, [run 47964240010](https://github.com/sugacookie1234/iris-v3-capable-laptop/actions/runs/47964240010). Uncommitted M6.6/M6.7 is covered only by the local checks recorded in VALIDATION.md.
