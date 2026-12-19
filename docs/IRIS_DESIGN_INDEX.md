# IRIS design baseline

The owner adopted the supplied design package and generalist addendum as the
design direction on **2026-10-28** and asked development to continue. Roadmap
features remain proposals until their implementation and acceptance evidence exist.

- [Master product and technical design](IRIS_MASTER_DESIGN.md)
- [Generalist architecture addendum](IRIS_GENERALIST_ARCHITECTURE.md)
- [Capability and delivery tracker](IRIS_CAPABILITY_TRACKER.md)
- [Architectural decisions](IRIS_DECISIONS.md)
- [Collaboration protocol](IRIS_CODEX_PROTOCOL.md)
- [Actual validation evidence](VALIDATION.md)
- [Reviewed task memory: first CAP-33 slice](TASK-MEMORY.md)
- [Offline evaluation: first CAP-34 slice](OFFLINE-EVALUATION.md)
- [Business feasibility: first CAP-28 slice](BUSINESS-WORKSPACE.md)
- [Current sprint handoff and backlog](SPRINT-BACKLOG.md)

Preserved source snapshots and a linked index were also imported into the owner's
configured Obsidian vault under `IRIS/Design/2026-10-28/` and `IRIS/Start Here.md`.
The separately supplied personal profile is a provenance-labelled vault note,
outside this repository. It is not a source-code fixture, global system prompt,
or a bulk import into the confirmed-memory database.

## Reconciliation with the working code

- Baseline: `9db02a7` contains voice endpoint detection, follow-up listening and
  tray standby. Actual microphone and OMEN acceptance are still outstanding.
- Desktop control slice: **CAP-21**, explicit Windows app/folder and system-volume
  actions, plus a fixed workspace routine that is a precursor to **CAP-15**.
- Current generalist slice: **CAP-30/31**, bounded local action receipts and a
  read-only tool/model/workflow inventory. See [usage and coverage](ACTION-HISTORY.md).
  Broader trace/cost coverage and runtime health verification remain pending.
- **CAP-32 first execution slice:** bounded read-only proposal validation, a local
  preview and a fixed search/read/draft recipe. Source revisions and excerpt spans
  are checked independently. **CAP-22/32 background slice:** this fixed recipe now
  has durable encrypted job records, visible progress, cancellation and explicit
  restart recovery. General planning and jobs with external effects remain pending.
  [Vault and planning usage](OBSIDIAN-READING.md), [job controls](BACKGROUND-JOBS.md).
- New action handlers must pass through the existing `ToolExecutor` and authority
  checks. App launches use YELLOW approval and distinguish launch requests from
  independently observed windows. One workspace approval covers exactly Chrome,
  Obsidian and the configured folder selected by the owner in this conversation.
- Filename search and a concise daily briefing use the existing bounded local
  data sources. They do not create a new knowledge store or external connector.
- The workspace routine is explicitly requested; double clap continues to start
  conversation. It does not imply arrival at home or start apps automatically.
- No general planner, autonomous code modification, new monitor, external account
  connection, personal-data training or automatic skill installation is enabled
  by adopting these documents.

The supplied protocol's sample audit-only handoff is retained as a reference; it
does not supersede the owner's current request to continue implementation. Source
and tests determine what works. Keep this index and the tracker aligned as slices
are delivered, and keep personal content out of commits even for a private repo.

## M6.8 local execution slice

Exact approved multi-file replacements now publish a disposable project, with separately approved trusted offline checks, receipts and restart recovery. Strong arbitrary-code isolation and native hardware acceptance remain unverified. See [M6.8 implementation and evidence](M68-MULTIFILE-EXECUTION.md). M6.6–M6.8 remain uncommitted and unpublished.

## M6.9 connected readiness slice

[Conversation context, natural project proposals and acceptance evidence](M69-REAL-USE-READINESS.md). Exact host approvals remain separate from model suggestions and verified outcomes. Actual model intelligence and native acceptance remain unverified.

## M7.0 local model measurement

[Model compatibility, publication readiness, evaluation and training decision](M70-MODEL-BENCHMARK.md). The new local-only evaluator is executable; actual model inference remains untested pending separate runtime/weights approval. Production model defaults and host authority are unchanged.


## M6.10 — December 13, 2026

Default-off real scratch-note pilot added to Projects and explicit `/notepad` commands. Exact owner approval binds new file, fixed executable/hash and text; the host verifies file bytes and the launched process's native editor text. No keystrokes, clipboard, existing-window attachment or model authority. Cancel/disable revokes authority; partial effects may remain for manual cleanup. Classic Windows 10 builds 19041–19045 only; packaged Windows 11 Notepad is blocked before effects. **Live/hardware acceptance PENDING**, not established by mocked adapter tests.

See [M6.10 scope, safety boundary and exact manual acceptance](M610-FIRST-WINDOWS-CONTROL.md). Local model experimentation/downloads/inference/fine-tuning are paused until IRIS runs on the HP OMEN; prior M7.0 proposed next steps are deferred. No commit, push or merge.


## M6.11 — Windows productivity sprint (final validation December 14, 2026)

Three approval-gated workflows now share Projects, deterministic chat routing and durable host receipts: UIA-based modern Notepad document editing/save/readback, bounded Calculator button/result verification, and restricted Shell/Explorer navigation plus file metadata. The existing Project Assistant can inspect an approved README, prepare a disposable copy, and hand it into these workflows. Review-and-run buttons preserve exact digest binding internally; no digest entry is required. Completed and attempted steps, identity and result hashes are retained; restart does not restore authority.

**Live Windows 11 acceptance remains pending.** Real temporary-file copy/search and host receipt flows were exercised; application interactions used controlled/simulated adapters. Installed Windows PowerShell 5.1 UIA types, constructors and broker syntax passed offline checks without window inspection. Unsupported providers/locales, ambiguous targets and existing Calculator processes fail closed. The old M6.10 classic adapter remains gated and unchanged.

Final Python: **1409 passed, 4 skipped (1413 run)**. Desktop: **16 checks passed**, plus app/Projects syntax. Focused before final background-Calculator safeguard: 55 passed; the safeguard and its fixture are covered by the final full run. CAP-34: **473/473 baseline, 473/473 candidate; zero regressions**. The earlier unchanged pre-safeguard full run also passed 1409 with 4 skipped, and CAP-34 passed 473 per arm. Final gates were rerun after the safeguard; earlier logs are retained. These counts establish contracts, not physical desktop or model reasoning quality.

See [implementation, exact owner demonstration and live limitations](M611-WINDOWS-PRODUCTIVITY.md). Evidence: `D:\I.R.I.S\m611-validation`. All local model work remains paused until IRIS runs on HP OMEN. No live desktop operation, Chrome interaction, model download/inference/training, microphone or system-setting change; no commit, push or merge.

The first final-snapshot rerun on December 14 was interrupted by a full C: drive and is not counted as a pass. Only this sprint's generated test copy/evidence were moved to D:, and subsequent test TEMP/TMP and logs were directed to D:. No owner files were deleted; the disk recovery itself changed no implementation, assertions or deadlines, and the interrupted log is retained. The earlier pre-safeguard full pass remains historical evidence; the final D: run supplies the final result.

The first D: recovery run passed 1409 tests with 4 skipped. A final review then added rejection of hard-linked files before reading/editing disposable documents; the existing containment test was extended without adding synthetic cases. The final Python, desktop and CAP-34 gates were run again on the final source after that safeguard. All earlier logs remain retained.
