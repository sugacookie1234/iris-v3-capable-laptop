# M6.8 — Multi-file execution and isolated verification foundations

Implemented locally on December 9, 2026, on `sprint/evaluation-business-os`. Published baseline remains `888617c`. M6.6/M6.7 and this milestone remain uncommitted; no push or merge occurred.

## Working workflow

Project Assistant now coordinates up to five existing inspected UTF-8 files in a single disposable transaction. Originals remain read-only. The existing Projects interface provides manifest preview, exact application approval, progress refresh, separate test preview/approval, historical test recall, checkpoint history and recovery controls. No separate dashboard or global orchestrator was added.

1. Select an explicit local project and inspect its exact permitted files using Projects or `/assist inspect a.json | b.json`.
2. Submit `/assist transaction <JSON array>`. Each array entry contains exactly `path`, `base_sha256` (the inspected text hash) and `replacement`.
3. Review every replacement, original raw hash, full diff and exact disposable destination. Submit the returned `/assist apply-transaction <id> <digest>` and approve its immutable tool plan.
4. Application reports per-file identities/hashes and **APPLIED; tests not executed**. A historical checkpoint is saved when storage is available.
5. Submit `/assist test-preview <transaction-id> <configuration JSON>`. Review the fixed interpreter/argument vector, runner hash, working directory, all file identities/hashes, environment allowlist and limits. Run only through the returned `/assist run-test <run-id> <digest>` and a separate host approval.
6. Review actual stdout, stderr, exit status, result state, receipt and checkpoint. A failed test is **TEST FAILED**, even though application succeeded.
7. After restart, use `/assist transaction-status <id>` or `/assist test-status <transaction-id> <run-id>`. No operation resumes automatically.

Example test configuration: `{"name":"json-contract","expected":{"a.json":{"version":2},"b.json":{"version":2}}}`. `{"name":"python-syntax"}` is also supported for a transaction consisting only of Python files. These are trusted host checks, not execution of project-defined tests. Existing single-file M6.7 commands remain available.

Bounds: one to five replacements, 8,000 characters per source/replacement, visible relative paths of at most eight components, no hidden/credential-like files, hardlinks, symlinks or junctions. The existing chat endpoint's 12,000-character request limit also applies. Creates, deletes, renames, mass operations and edits to the original workspace are unavailable.

## Transaction and crash recovery guarantees

Exact approval binds the original project, source paths, file identities, original hashes/content, replacement operations/content, transaction ID and destination. Every source is re-observed before any transaction file is written. A changed source rejects the entire operation.

Each operation exclusively creates a private runtime directory containing an immutable manifest, append-only journal events, a staging tree, and eventually the published project. Windows path handles reject redirected ancestors. All staged files and the complete tree are checked before publication; extra files or directories prevent claiming an approved transaction. Publication uses a same-volume directory rename to a previously absent destination. Existing destinations are never replaced.

This delivers all-or-nothing publication of a new disposable project, not transactional in-place writes to the original workspace. The source never needs rollback because it was never modified. An ordinary failure before publication leaves only unpublished staging. Incomplete, changed or externally interfered-with data is retained; no automatic deletion or rollback overwrites user work. Effects after an interruption are reported uncertain until independently inspected.

Recovery: `/assist recovery-preview <id>` requires the original exact host approval plus all complete staged or published files matching the manifest. It presents current file identities and an exact recovery digest. `/assist recover-transaction <id> <digest>` requires a new host approval, revalidates every file, and either publishes an intact stage into an absent destination or re-observes an intact published project. Partial/incomplete stages and concurrent modifications are not repaired by overwriting; explicit manual review or a new transaction is required. Recovery does not run tests. Journal contents alone cannot grant authority.

## Runner, process isolation and limits

Local inspection found no Docker or Podman command and found an installed Ubuntu WSL distribution. WSL presence does not demonstrate a configured filesystem/network sandbox. Reading Windows Sandbox feature status required elevation, so its availability was not established. No environment, container, distribution or VM was launched or installed.

Accordingly, arbitrary project code, package installations, pytest/npm discovery, model-generated commands and shell interpolation remain blocked. The only runnable worker is the reviewed host-owned `project_test_worker.py`, with a fingerprint bound into the preview. It receives bounded snapshots of the approved files through stdin; it never imports or executes those files. Its audit hook rejects filesystem opens, networking, subprocesses and ctypes after startup. These are defensive restrictions on trusted code, not OS-level filesystem/network isolation.

The exact base Python interpreter runs with `-I -S -B`, an explicit disposable-project cwd and an environment containing only SystemRoot/WINDIR (when present) and dedicated TEMP/TMP paths. No provider credentials or owner environment is passed. JSON-contract checks assert exact expected JSON per file; Python-syntax checks parse only. Neither proves general project behavior.

A Windows Job Object is assigned before stdin releases the trusted worker. Limits: one active process, 128 MiB committed process memory, ten seconds job CPU time, five seconds wall time, 32 KiB per stdout/stderr stream, kill-on-job-close and no breakaway allowance. The surrounding ToolExecutor has a 25-second bound. Assignment/limit failure closes execution; there is no weaker fallback. The base interpreter is used directly because Windows' virtual-environment launcher needs a second process and was correctly rejected by the one-process limit.

These process controls follow Microsoft's [Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects) and [extended-limit structure](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information) contracts. They do not establish safe arbitrary-code execution.

Completed runs retain unique request/result JSON plus stdout/stderr artifacts. Timeouts and output-limit breaches terminate the job. Cancellation of the outer executor kills its worker; closing that worker's job handle also kills the test child. A sudden outer cancellation/crash can leave only partial artifacts and no captured final exit status; recovery reports unknown rather than inventing one. No automatic retry occurs.

## Verification, receipts and continuity

Test approval binds all file identities/hashes, runner identity, configuration, run ID and cwd. Every input snapshot is checked before the process and every output revision after it. Independent host verification repeats the fixed checks and validates recorded output/artifacts. A stored test cannot verify newer file contents, replaced identities or a changed tree.

Existing ActionHistory receipts additionally bind the verified result digest for transaction apply/recovery/test tools. This is host-written metadata, not a model-supplied verification flag. Historical recall matches exact argument/correlation/receipt/result digests and current file observations. Edited result JSON or stdout artifacts cannot borrow an earlier passing receipt.

Existing protected ProjectContinuity and WorkingContext hold historical summaries and receipt references. No pending approval, source selection or command authority returns after restart. Retention limits still apply; if a required receipt is missing, the result becomes unverified. Checkpoint storage failure does not retry an already performed operation.

The paired read-only progress endpoint can refresh per-file staging/publication status while chat execution is busy. It cannot select a project, run a command, approve or resume work. Unpaired requests are rejected. Model routing, Council, OpenJarvis and the default-off UFO simulation retain their existing authority boundaries; no real Windows control or autonomous specialist execution is enabled.

## Retained end-to-end demonstration

The offline demonstration applied coordinated changes to `a.json` and `b.json`, separately approved and ran the trusted JSON-contract worker, closed/recreated DesktopRuntime, and recalled a matching historical result. It then injected a failure immediately before publication, restarted again, explicitly recovered the complete stage, and passed a separately approved verification run.

Initial transaction: `beb8aad697ab47ce851973c573857e97`; test run: `8bb706ac8bac48ce9eca36a9dcaccabb`. Recovered transaction: `0c8c26df6a724635b2f5bdecaedcfe61`; test run: `666e54faef664381975bc1ac02ea7fc4`. Original source hashes remained unchanged. Checkpoints used actual Windows DPAPI in the disposable demonstration directory. Approval clicks were represented by an explicit synthetic test harness; no native UI or hardware acceptance is claimed. No provider calls occurred.

## Python acceptance

M6.7 reproducible baseline: 47 focused tests passed before edits. Initial M6.8 tests found an accidentally collected helper and the venv-launcher/process-limit incompatibility. The helper was renamed and the runner now uses the exact base interpreter; limits were not relaxed. C: disk exhaustion interrupted the first log. All subsequent fixtures and evidence use D:, with no deletion of old evidence or protected data.

Expanded regression: **115 passed**. Final destination-binding/security checks: **36 passed**. Complete final suite: **1366 passed, 4 skipped (1370 run)**. Original assertions and existing timeouts remain intact. Raw failures and successful logs are retained.

The new reparse-point rejection test simulates a redirected entry; it does not create a real Windows junction. Interruption tests inject failures rather than cutting physical power. Subprocess exits, timeouts, output overflow and cancellation use real local child processes.

## Desktop JavaScript acceptance

**14 desktop checks passed**, plus application/Projects syntax. Coverage includes multi-file command wiring, progress refresh during an outstanding operation, separate test controls and safe text rendering. No Chrome automation, native OMEN launch, microphone or physical voice tests occurred.

## CAP-34 acceptance

# IRIS offline evaluation

Gate: PASS
- baseline: 464/464 contract cases passed
- candidate: 464/464 contract cases passed
- Regressions: 0

Reviewed memory adds a coverage caution but does not change the executable plan. No task-correctness improvement is demonstrated. No learned behavior is promoted.

Deterministic routing, plan validation, local source research, interruption and memory contracts. No live web research, LLM reasoning-quality score or commercial evidence.

## Preservation and Git

All **2535 protected hashes** matched the M6.8 baseline, including the previously investigated databases. Their older attribution remains unresolved; this sprint did not change their contents. HEAD/main, original staging and `tatus -sb` remain unchanged. Index bytes unchanged: True. Tested implementation files match the delivered source. Diff checks passed. No commits, pushes or merges occurred.

## Remaining engineering work

Strong filesystem and network isolation must be established and reviewed before running untrusted project code. Next priorities: an explicitly provisioned VM/container runner, streaming partial logs through outer cancellation, bounded durable transaction discovery/retention, and reviewed multi-file in-place editing with compare-and-swap rollback. Partial-stage repair currently requires manual review/new work; it does not silently finish missing files. Real-model planning, native hardware/voice acceptance and live UFO application control remain deferred.
When native acceptance is separately authorized, repeat the two-file disposable demonstration through Projects: inspect, deny once, preview/apply, separately approve the JSON check, restart and recall the checkpoint. Confirm displayed paths and receipts. Physical microphone, double-clap and voice checks require the owner's hardware participation and remain outside this sprint's acceptance.
