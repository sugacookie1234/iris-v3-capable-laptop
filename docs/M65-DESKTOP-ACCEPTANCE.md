# M6.5 native desktop acceptance — December 7, 2026

Project Assistant completed acceptance in the actual Windows WebView desktop using a disposable README and separate runtime data directory. Synthetic reasoning and a loopback-only provider endpoint prevented paid model calls. This proves the explicit workflow, not model intelligence or microphone performance.

## Desktop acceptance

- Projects panel: select exact folder through host approval; inspect selected README through separate approval. Denial reports not approved and does not publish a report.
- Approved inspection: source path, line 2, content hash and ActionHistory receipt rendered. Latest chat inspection receipt: `6b78d7a0-74c7-4544-8127-83935e8bd596`. Git correctly reported unavailable for the non-repository fixture.
- Checkpoint: approved save using Windows protected storage; historical checkpoint `3fef390186fc458bbaabbd53ddc451f3` recalled after actual process restart. Fresh inspection still required fresh selection.
- Patch: exact JSON replacement, unified diff, proposal identity/digest and separate approval worked. UI reported applied: no, tests executed: no, tests passed: unknown, outcome verified: no. Original README bytes remained unchanged (SHA-256 `0b7fbdb29f9dfe0dcd1cda1803f18e7e0c2bb459e9f615324eaf33e05c121ca2`).
- `/assist` selection and inspection worked after startup repair. Explicit OpenJarvis brief returned deterministic offline counts; it received no project text or independent tool authority.

## Reproduced failures and repairs

Approval originally closed Projects and hid results. The panel now stays open under the approval dialog; regression coverage verifies state survives denial. Fields/results have usable block layout.

A native launch returned assets successfully but stopped at `DoubleClapDetector is not defined`. The new desktop loader waits for pairing and initializes dependencies sequentially, verifies readiness, keeps controls inert until ready, and exposes an explicit failure/reload state. Optional web fonts load after readiness. Native relaunch reported desktopReady true with no captured script errors; controls then worked.

Earlier attempts included a transient failed-fetch response, an OpenJarvis three-second timeout, duplicate disposable launch processes, and interrupted desktop focus. Clean single-instance acceptance succeeded; timeout limits were not relaxed. The acceptance launcher and its diagnostics are external evidence, not production features.

## Python checks

Initial M6.5 full suite: 1,289 passed, 4 skipped. Latest combined M6.5/M6.6 full suite: 1,307 passed, 4 skipped (1,311 run, 312.760 seconds). This full run preceded the final JavaScript loader/static-route repair. Post-repair focused desktop, security, Project Assistant and UFO suite: 76 passed in 24.359 seconds.

A concurrent earlier full run had one workflow approval failure; isolated rerun passed and subsequent full run alone passed. Timing contention is suspected, not established. A focused harness attempt had malformed process-only Git configuration; corrected configuration passed. Restricted Windows ancestor access and missing disposable-copy prerequisites caused earlier failures; no safety checks were weakened.

## Desktop checks

All 14 JavaScript desktop checks passed, including Projects, approval-panel retention and loader success/failure cases. Application syntax checked. Native acceptance is recorded above; automated checks do not stand in for hardware voice acceptance.

## CAP-34

Initial M6.5: 388/388 per arm. Latest combined tree: 406/406 per arm, zero regressions, gate PASS. This is deterministic contract coverage, not a reasoning-quality improvement claim.

## CI and diff

The workflow line-18 scalar is quoted; pinned actions, hash-required tooling installation and permissions remain intact. Projects and loader checks are added. Local YAML parsing validates syntax; GitHub-hosted CI remains unverified. No push or merge is authorized.

## Preservation and limits

Original changes and empty index were snapshotted before work. Before commit, HEAD, main, index bytes and unrelated `tatus -sb` matched the baseline. Of 2,424 protected-file hashes, three local SQLite databases changed since the previous clean check: action history, jobs and reminders, all last written December 5 at 00:53:43 UTC. Attribution is unresolved; they were not restored or included in the commit. All other protected hashes matched. This discrepancy prevents claiming complete byte-for-byte protected-state preservation.

No private owner data belongs in the review bundle. Local evidence retains failed and successful runs. Production model defaults and owner settings were not intentionally changed.

## User-required hardware acceptance

Start IRIS normally and test microphone capture, double-clap wake, spoken approve/cancel and speaker playback with a disposable request. Confirm cancellation stops the intended operation. These require the owner's physical microphone/speaker and have not been verified. Real-model reasoning and actual patch application/test execution remain outside this milestone.


## December 8 hosted CI update

The historical unverified-CI statements above are superseded for published M6.5 plus the approved fixture fix: Windows checks passed at `888617c`, [run 47964240010](https://github.com/sugacookie1234/iris-v3-capable-laptop/actions/runs/47964240010). Uncommitted M6.6/M6.7 is covered only by the local checks recorded in VALIDATION.md.
