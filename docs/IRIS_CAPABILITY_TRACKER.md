# I.R.I.S. v3 — Capability & Delivery Tracker

> **Tracker version:** 0.1.0-draft · **Baseline date:** 2026-10-28 · **Reference commit:** `9db02a7e9b3ed9dcc4e28dc64270a802cbe4ad28`  
> **Source of requirements:** [Master Design](IRIS_MASTER_DESIGN.md). **Source of validation:** test logs, linked commits/PRs and [`VALIDATION.md`](VALIDATION.md).  
> **Rule:** Repo-reported != automated-test-verified != owner live-verified. Update evidence before advancing a status.

## Status vocabulary

| Status | Meaning |
|---|---|
| `IDEA` | Proposed but not accepted into scope. |
| `DESIGNED` | Requirements drafted, no implementation claim. |
| `REPO-REPORTED` | Documented and/or source present; current test not rerun by this design review. |
| `IN-PROGRESS` | Active implementation branch/PR, not yet accepted. |
| `TESTED` | Identified automated tests passed against a pinned commit; external/hardware acceptance not necessarily done. |
| `LIVE-VERIFIED` | Specified real-provider/actual-device acceptance passed and evidence recorded. |
| `BLOCKED` | Dependency or permission prevents work; record blocker. |
| `DEFERRED` | Deliberately excluded from the current milestone. |

Do not use a single ambiguous “done” marker. `TESTED` and `LIVE-VERIFIED` require date, exact commit and evidence URL. Mixed-feature modules remain in `REPO-REPORTED` until each acceptance condition is satisfied.

## Capability matrix

| ID | Capability | Baseline (2026-10-28) | Next target | Acceptance evidence needed |
|---|---|---|---|---|
| CAP-01 | Conversational identity and modes | REPO-REPORTED | M0 | Confirm introduction/source sync, follow-up handling and non-fabrication tests |
| CAP-02 | Model router: FAST/DEEP | REPO-REPORTED | M0 | Current route/provider tests, latency and fallback errors |
| CAP-03 | LLM Council | REPO-REPORTED | M0/M7 | Distinct model IDs when claimed; partial failures; live budget-aware Council |
| CAP-04 | Persistent approved memory | REPO-REPORTED | M1 | Review/edit/delete/restart/privacy tests |
| CAP-05 | Obsidian/local notes | REPO-REPORTED | M1 | Scoped reads/writes; vault path and rollback acceptance |
| CAP-06 | Windows desktop HUD & tray | REPO-REPORTED | M0/M2 | Actual OMEN UI/tray acceptance; visible truthful states |
| CAP-07 | Double clap + voice conversations | REPO-REPORTED | M2 | ≥100 real-room trial matrix; measured false positives/misses |
| CAP-08 | Fish Audio + Whisper fallback | REPO-REPORTED | M0/M2 | OMEN microphone, playback, local fallback and cost handling |
| CAP-09 | Local tasks, goals, reminders | REPO-REPORTED | M0/M1 | Current automated suite + desktop notification acceptance |
| CAP-10 | Automatic organisation & Activity | REPO-REPORTED | M0/M1 | Semantic extraction quality; correct action reporting; undo |
| CAP-11 | Explicit web research | REPO-REPORTED | M0 | Actual sourced search, quotas and privacy mode check |
| CAP-12 | Optional SMS / inbound phone | REPO-REPORTED | M6 | Provider setup, live delivery/call, owner authentication |
| CAP-13 | Personal event and case awareness | DESIGNED | M1 | Provenance, timestamps, status, retention and restart tests |
| CAP-14 | Interest monitoring | DESIGNED | M5 | Deduped, source-grounded change detection; pause/quiet hours |
| CAP-15 | Welcome Home Scene Engine | DESIGNED | M2 | Real clap → apps → truthful briefing → voice → follow-up |
| CAP-16 | ChatGPT memory import review | DESIGNED | M3 | Local parser, dedupe, sensitive review, rollback, no Git leakage |
| CAP-17 | Calendar connection | DESIGNED | M4 | Real read, stale-data logic, scopes, source consistency |
| CAP-18 | School email monitor and drafts | DESIGNED | M4/M5 | Authenticated thread retrieval, draft only, reply detection |
| CAP-19 | Notion data integration | DESIGNED | M4 | Approved page reads; bounded writes and permission checks |
| CAP-20 | Spotify/local playlist control | DESIGNED | M2/M4 | Real player/device response, unavailable-path fallback |
| CAP-21 | Governed general Windows/browser control | IN-PROGRESS | M4/M7 | Fixed app/folder launch and CoreAudio volume adapter slice is implemented with approval/verification tests; general screen control and actual OMEN launch/volume-change acceptance remain outstanding. See [validation](VALIDATION.md). |
| CAP-22 | Durable multi-step agent jobs | IN-PROGRESS | M7 | Fixed local notes recipe has encrypted durable state, cancellation, bounded explicit retries and restart recovery. External-effect idempotency, compensation and delegated jobs remain pending. See [job controls](BACKGROUND-JOBS.md). |
| CAP-23 | Reusable Skills framework | DESIGNED | M7 | Manifest validation, sandbox and skill injection tests |
| CAP-24 | Coding-agent delegation | DESIGNED | M7 | Isolated worktree, diff/test evidence, no unsanctioned merges |
| CAP-25 | Unified remote context | DESIGNED | M6 | Phone has bounded shared case access; channel restrictions |
| CAP-26 | Proactive digest/notification policy | DESIGNED | M5 | No duplicate or stale alerts; owner quiet hours and pause |
| CAP-27 | Always-on companion worker | DEFERRED | M8 | Service survives laptop sleep; secure sync and real costs |
| CAP-28 | Business operations workflows | IN-PROGRESS | M8 | Local supplied-evidence feasibility workspace and cost comparisons implemented; live research, recurring operations and commercial connectors remain pending |
| CAP-29 | Cost/privacy/security dashboard | IN-PROGRESS | M5/M7 | Durable provider admission and local adversarial assessment implemented; installer update, plaintext storage and broader security acceptance remain open |

## Progress rollup

- **Baseline counts:** 12 `REPO-REPORTED`, 16 `DESIGNED`, 1 `DEFERRED` (29 total). These are **not** completion percentages.
- **Last full offline suite:** November 3, 2026 development branch: 935 tests run, 931 passed / four skipped; all ten desktop JavaScript checks passed. Paired offline evaluation: 70/70 per arm, zero regressions. See `docs/VALIDATION.md`.
- **Current highest-value milestone:** M0 software baseline audited; complete OMEN hardware acceptance. CAP-30/31 receipts and CAP-22/32 fixed background notes jobs are implemented. CAP-33 reviewed summaries, CAP-34 offline contract evaluation and the first CAP-28 local feasibility workspace are implemented. Next: business evidence provenance and data lifecycle. Broader planning and M1/M2 remain pending.
- **Known gaps:** OMEN mic/voice hardware acceptance, external app connectors, phone's access to desktop memories, general desktop autonomy, persistent cross-app jobs, always-on operation.

## Active milestone board

| Milestone | State | Exit criteria | Links / notes |
|---|---|---|---|
| M0 Baseline/design adoption | SOFTWARE AUDITED; HARDWARE PENDING | Review and approve this spec; test current main; note discrepancies | Owner adopted design on 2026-10-28. Full offline suite passed on 2026-10-28. OMEN mic, voice and app-launch acceptance remain pending. |
| M1 Awareness foundation | NOT STARTED | Event/case/interest schema + provenance and consent UI tests | Depends M0 |
| M2 Welcome Home scene | NOT STARTED | One actual hardware end-to-end scenario succeeds | Depends M1 (partial), wake baseline |
| M3 Memory import | NOT STARTED | Local export import with preview, consent and undo | Depends M1 |
| M4 App connectors | NOT STARTED | One connector at a time, scoped OAuth and live acceptance | Depends M0 |
| M5 Watchtower v1 | NOT STARTED | One real new update, no duplicates, quiet hours | Depends M1 + relevant M4 |
| M6 Unified phone | NOT STARTED | Authenticated remote view of approved context | Depends M1, phone setup |
| M7 Skills and jobs | IN-PROGRESS | Fixed read-only notes jobs with progress, cancellation and recovery | General jobs, trusted skill loading and coding-agent delegation pending |
| M8 Business/always-on | FIRST LOCAL SLICE | Local feasibility implemented; hosted worker and autonomous operations deferred | See BUSINESS-WORKSPACE.md; broader dependencies M5–M7 |

## Risk and blocker register

| Key | Severity | Risk | Mitigation / decision |
|---|---|---|---|
| R-01 | High | Public GitHub repository leaks personal memory, logs or keys | Keep private data out of repo; secret scan, `.gitignore`, fixture-only tests |
| R-02 | High | Prompt injection through email/web/skills | Explicit tool schemas and origin-aware permission enforcement |
| R-03 | High | Duplicate external actions on retry/restart | Idempotency keys, receipts, uncertain status and reconciliation |
| R-04 | High | Desktop/phone auth confusion | Channel scopes, owner verification, fresh RED approvals |
| R-05 | Medium | Voice demos overstate real microphone reliability | Hardware test matrix and measured false positives |
| R-06 | Medium | Monitoring cloud bills, provider quotas, SMS delivery | Daily/monthly caps, backoff, explicit subscriptions and delivery status |
| R-07 | Medium | Codex work is uncommitted or ahead of design baseline | Review latest commits, branch hygiene, change log |
| R-08 | Medium | Local SQLite sensitive records are not encrypted at rest | Dedicated encryption/backup milestone before bulk personal import |

## How to update after every Codex feature

1. Identify affected capability IDs and the approved requirement section.
2. Add commit/PR reference, exact test command/result/date and whether a human hardware/provider check occurred.
3. Advance the status only according to the vocabulary above. A passing unit test does **not** imply `LIVE-VERIFIED`.
4. Record remaining gaps, cost/privacy concerns, and the next specific task.
5. Update `docs/VALIDATION.md` for test evidence and `IRIS_DECISIONS.md` for material design changes.
6. Keep this table up to date on the same branch/PR as the code change.

### Change entry template

```text
Date (YYYY-MM-DD):
Capability IDs:
PR / commit:
Status before -> after:
Code paths changed:
Automated test command + count:
Live/manual test + device/provider:
Privacy/cost/permission impact:
Unresolved limitations:
Next action:
```

## Generalist addendum requirements

The owner also supplied [the Generalist Architecture addendum](IRIS_GENERALIST_ARCHITECTURE.md).
These capabilities are separate from the existing model router and tool registry:

| ID | Capability | Status | Acceptance still needed |
|---|---|---|---|
| CAP-30 | Privacy-safe outcome traces | IN-PROGRESS | Tested desktop/chat-tool receipts, retention, deletion, privacy and interruption recovery. Route/model/cost tracing, background and phone coverage remain pending. |
| CAP-31 | Unified read-only capability registry | IN-PROGRESS | Tested typed tool/model/host-workflow inventory and local capability answers. Configuration is not live health; broader specialist/connector inventory remains pending. |
| CAP-32 | Validated task DAG proposals | IN-PROGRESS | Bounded proposals, preview and background search/read/draft execution with source checks, visible cancellation and explicit restart recovery implemented. General planning and external-effect jobs remain pending. |
| CAP-33 | Verified experience memory | IN PROGRESS | Reviewed fixed-notes metadata summaries, provenance, retention and restart checks implemented; general experience learning pending |
| CAP-34 | Offline improvement evaluation | IN-PROGRESS | Paired offline contract suite, guidance ablation and failure/regression gate implemented; frozen holdout and measured candidate improvement remain pending |
| CAP-35 | Scoped specialist workers | DESIGNED | Typed input/output, bounded delegation and no inherited blanket authority |
| CAP-36 | Supervised routing/skill improvement | DESIGNED | Evidence, owner-reviewed promotion and rollback |
| CAP-37 | Visual explanation engine | IN-PROGRESS | Authenticated shared-state workspace and readiness/recovery implemented; final native stress/startup/reauthentication still failing, OMEN acceptance pending |
| CAP-38 | Interactive decision cards | DESIGNED | Stable scoped decisions, selection persistence, stale-response rejection and approval isolation pending |

### 2026-10-28 adoption and desktop slice

- Imported the design package and generalist addendum, plus provenance-labelled
  personal context into the configured vault. Personal text is outside Git.
- CAP-15 remains DESIGNED: the explicit fixed workspace routine is a precursor,
  not an automatic homecoming scene or a live-verified clap-to-app sequence.
- CAP-16 remains DESIGNED: storing the supplied profile as a vault note does not
  implement a ChatGPT export parser, confirmed-memory migration or review/undo UI.
- CAP-21 is IN-PROGRESS: fixed adapters and permission handling are present and
  tested with fake apps; only native volume *reading* has been checked live.
  Code: [`b63853c`](https://github.com/sugacookie1234/iris-v3-capable-laptop/commit/b63853c640b64f7adcebf10573e7cdb006b46bff).
  Evidence: 53 focused Python tests and the desktop JavaScript check passed on
  2026-10-28; see [validation](VALIDATION.md). This does not mark the complete
  general Windows-control capability as TESTED or LIVE-VERIFIED.
- No AGI claim, autonomous planner, source-code self-modification, new account
  connector, automatic scene or monitoring subscription has been introduced.

### 2026-10-28 action history and capability awareness

- Code: [`fd040ee`](https://github.com/sugacookie1234/iris-v3-capable-laptop/commit/fd040ee621bf4b60962145afd4534869120e9930).
- CAP-30/31 changed DESIGNED → IN-PROGRESS. Commands and privacy scope are in
  [Action history](ACTION-HISTORY.md); exact checks are in [Validation](VALIDATION.md).
- Receipts store only allowlisted metadata; no arguments, paths, result text,
  secrets or full transcripts. Local replies are excluded from future model prompts.
- Existing authority remains the execution boundary. An observer cannot approve,
  retry or promote generic handler success into independently verified success.
- Receipts retain up to 30 days / 1,000 entries with explicit confirmed erasure.
  Automatic organization keeps its separate Activity/Undo record.
- Capability inspection makes no network call and grants no permissions. The
  exposed schema follows current tool registrations and host configuration.
- No paid provider tests or real app/volume changes were performed for this slice.

### 2026-10-28 voice-noise correction (CAP-07/08)

- Code: [`8930ca0`](https://github.com/sugacookie1234/iris-v3-capable-laptop/commit/8930ca026b2bf1431cfcdd03808c86225c9df32a).
- Added local CPU speech detection before either cloud upload or local decoding,
  English-mode language validation, and conservative Whisper confidence checks.
- Rejected automatic recordings return quietly to standby, without creating chat
  messages or retrying another recognizer. Manual recording retains no-speech feedback.
- Synthetic noise and the public English speech fixture passed local acceptance;
  microphone false-positive/miss rates still require real-room and OMEN trials.
  Full evidence is in [Validation](VALIDATION.md); capability status is not promoted
  to LIVE-VERIFIED by fixture tests.

### 2026-10-29 vault retrieval and planning foundation

- Rechecked original design/profile imports locally; all source bodies match.
- Fixed encoded spaces, vault-relative wikilinks, skipped large notes and title
  ranking. Added local search and revision-checked paged reads, outside model
  history and automatic organization. See [vault reading](OBSIDIAN-READING.md).
- CAP-32 changed DESIGNED → IN-PROGRESS for strict bounded DAG validation and a
  three-stage preview. No automatic planner execution or verified research-to-draft
  run is claimed. The next slice must add typed outputs and actual source-bound
  execution through the existing authority layer.

### 2026-10-29 restrained voice and first executed notes plan

- Removed recognized acted vocal cues from speech rendering, kept chat text intact,
  and reduced Fish expressiveness. Device fallback uses the cleaned text too.
  See [voice delivery](VOICE-DELIVERY.md); spontaneous voice-model sounds still need
  actual listening acceptance. No voice model was changed or paid test performed.
- CAP-32 now has a fixed foreground search/read/draft recipe, with typed output
  checks, bounded source selection, current-source revision checks and exact
  excerpt validation. Every operation uses the existing tool authority boundary.
- The result is a source-excerpt brief, not an independent truth assessment or
  generated synthesis. Source text stays out of future model history and receipts.
- Next CAP-32 slice: visible background-job progress/cancellation and restart
  recovery before broadening general planning or adding CAP-33 experience learning.

### 2026-10-30 background notes jobs

- CAP-22 and M7 changed to IN-PROGRESS. Notes briefings now queue independently
  of chat, with a Jobs panel for progress, cancellation, results and explicit resume.
- Active work becomes interrupted after reopening IRIS; no automatic replay.
  Resume repeats the bounded read-only recipe with current source checks.
- Topics and results use Windows account encryption. Metadata and results remain
  outside model history and automatic organization. No model call is used.
- The worker and queue are bounded; stored results have retention and deletion
  controls. [Usage and limits](BACKGROUND-JOBS.md), [checks](VALIDATION.md).
- Next: CAP-33 reviewed, provenance-linked experience summaries, with retention
  and correction controls. This does not authorize self-modification or training
  on private notes, and broader planning remains a separate unfinished capability.

Security checkpoint (CAP-29): HTTP framing/concurrency defenses implemented; session bootstrap, rate quotas, protected data migration and comprehensive dependency audit remain incomplete. See SECURITY.md.

Conversation repair slice: CAP-21 natural aliases retain approvals; CAP-01/02 public educational context is preserved; CAP-08 speech presentation handles supported math/code formatting without a voice change; CAP-10 rejects leading educational note captures. CAP-37 still has only in-chat visuals. See CONVERSATION-SPRINT.md for limits and acceptance.

CAP-08/CAP-01: structured natural clock speech and bounded correction routing implemented; no physical voice acceptance claimed. CAP-29: process-local authenticated HTTP admission limits and speech-stream concurrency now implemented; provider-level fan-out, durable budgets and portable backups remain open.

CAP-29 continuation: durable desktop/phone-launcher provider admission, explicit encrypted database backup/new-folder recovery, CI action pins and phone framing tests implemented. Still IN-PROGRESS: remaining entry-point coverage, full data lifecycle, native acceptance and comprehensive supply-chain/authority audit. CAP-34 evaluates 92/92 cases per arm; CAP-37 has adversarial simulated DOM coverage. See SECURITY-CONTINUATION.md.

CAP-01/CAP-32/CAP-37 foundation: bounded local orchestration and stateful compound-interest conversation implemented using the existing renderer; no new tool authority. CAP-29 default provider admission and private local-result history isolation improved. Still in progress; see ORCHESTRATION-SPRINT.md. No general autonomous execution or native Visual Workspace claim.

CAP-37: separate native Visual Workspace, bounded interactive compound controls and two-way conversation state implemented; local real WebView2 smoke verified SVG/update/UI-to-host/close/reopen with synthetic data. Still requires target-device audio, multi-monitor and prolonged lifecycle acceptance. CAP-29 visual lease and revision tests preserve existing authority; no decision cards or private visual data added. See VISUAL-WORKSPACE-SPRINT.md.

## Stabilization closeout continuation

Stabilization: CAP-29 local pip upgrade verified; CAP-37 deterministic pairing/renderer readiness and recoverable asset handling implemented. Native repeated lifecycle/reauthentication acceptance remains a release gate, not completed by DOM tests. CAP-34/security assertions retained. Unified Intelligence 2.0 remains a handoff document only.

## Unified Intelligence 2.0 first slice — 2026-11-05

Supersedes the earlier handoff-only status: CAP-01/02/32 now include a default-off,
host-validated InterpretationV1 path using existing FAST inference, compound skills
and permission-checked workspace listing. CAP-34 has synthetic semantic contract
coverage. Existing IDs are retained; general intelligence/planning remains IN-PROGRESS.
See UNIFIED-INTELLIGENCE-2-DESIGN.md and UNIFIED-INTELLIGENCE-2-EVALUATION.md.
Offline verification is not real-model acceptance. CAP-37 native reliability remains
blocked; no new visual dependency or privilege was introduced.

## M3 shared context — 2026-11-05

CAP-01/02/32: host-owned bounded WorkingContextV1 now joins ordinary reasoning and
the experimental interpreter, with provenance/export policy, expiry, live scenario
revisions and explicit topic resets. Existing CAP-04 permanent memory is preserved;
this adds no persistent store or autonomous memory promotion. CAP-34 adds twenty
synthetic context tests. Scope remains default-off and IN-PROGRESS for the broader
intelligence roadmap; see final VALIDATION.md entry for automated evidence.
Project selection, generalized implicit topic detection and actual model quality are
not accepted capabilities. CAP-37 native reliability remains unresolved.

## M4 bounded plans — 2026-11-05

CAP-32 adds default-off three-step workspace proposals, non-executing previews,
exact host confirmation, existing per-operation approvals and sequential read-only
execution. CAP-30 receipts now have a session plan view referencing existing action
history; verification is limited to bounded returned data, not arbitrary objectives.
CAP-34 includes adversarial controlled-plan fixtures. Broader autonomous planning,
dynamic output mapping and durable effectful recovery remain IN-PROGRESS/deferred.
See Unified Intelligence design/evaluation and final VALIDATION.md results. No
live-model or native acceptance status is advanced by these synthetic tests.


## M4.5 evaluation readiness — partial

CAP-34 now includes intelligence-measurement contract checks. Separate offline
artifacts exercise 26 synthetic development scenarios with field-level scores,
actual disposable workspace handlers, refusal evidence, ledger admission and
fingerprints. Live benchmark transport, full reasoning-route comparison and
human-quality evaluation remain incomplete. No real-model intelligence or rollout
capability is accepted; M1–M4 remain default-off. Existing IDs are preserved.


## M4.5 benchmark-readiness update

CAP-34 now covers exact-model live admission, durable bounded accounting, configured
provider protections, fake-transport real-mode preflight, ordinary FAST/DEEP/Council
measurement, no-label export and local human review. Real-model competence remains
UNVERIFIED; human quality remains UNREVIEWED. Live pilot scope is intentionally limited
to synthetic response/interpretation/previews, with no owner-data access or rollout.
Existing capability IDs and default-off settings are preserved. See final validation.


## M4.7 conversational refinement

Canonical identity now gives clearer natural address/acknowledgement preferences,
short topic-transition guidance and proportionate analysis without duplicate prose
and tables. No postprocessor forces sir and no routing, tool authority or voice
provider setting changed. CAP-34 gains prompt-path and context-refinement regression
checks. Real-model personality consistency and context comprehension remain UNVERIFIED;
local human-review ratings remain UNREVIEWED. See final VALIDATION.md evidence.

## M5 continuity delivery evidence

TESTED (offline): explicit protected project identity, five task ID/revision links,
three-step existing read-only workflows, durable metadata, conservative restart
inspection and fresh-plan-only continuation. Existing capability IDs are preserved;
CAP-34 adds 24 continuity contracts (237/237 per arm). Full Python 1,138 passed/four
skipped; JS12 passed. No real-model or native hardware acceptance is claimed.

Limits: ten projects/ten recent workflows each; account-bound DPAPI; no portable
project backup yet; no automatic selection, replay, provider export, goal linking,
folder ingestion or effectful recovery. Private WorkingContext reference never enters
cloud prompts. Experimental default remains off. See DESIGN.md/VALIDATION.md.

## M5.1 portable continuity delivery evidence

TESTED (offline): existing encrypted backup now supports validated project envelopes,
in-memory source-account unprotection, portable archive encryption, destination-account
reprotection and inspection-only recovery. Old archives remain compatible; old builds
reject new project stores. Source preservation, no-clobber publication and historical
authority isolation are covered. Existing capability IDs are unchanged.

Evidence: 45 focused tests; full Python 1,153 passed/four skipped; JS12 passed;
CAP-34 252/252 per arm, zero regressions. Real single-account DPAPI plus synthetic
cross-account keys, not physical cross-device acceptance. No provider inference or
experiment activation. Physical transfer, power-loss behavior and native reliability
remain unverified; see VALIDATION.md and ENCRYPTED-BACKUP.md for exact limits.

## M6 offline evaluation preparation

TESTED: separate 22-case context/interpretation/planning/security development corpus;
pre-host plan field scoring; dependency metric; identical-task offline reasoning-route
comparisons; private project exclusion; case+prompt-bound preflight; unchanged raw
response review with optional model blinding. No new capability authority or IDs.

Evidence: 34 focused tests; full Python 1,162 passed/four skipped; JS12; CAP-34 261/261
per arm, zero regressions. 28 fake calls produced 24 unscored response records. These
are measurement/contract results only. Real-model quality is PENDING, rollout is NOT
AUTHORIZED. No owner data export, live inference, hybrid routing or model promotion.
Exact proposed pilot and limitations: UNIFIED-INTELLIGENCE-2-EVALUATION.md.
# M6 corrective evidence — 2026-11-06

Existing capability IDs and permissions retained. Offline-tested context serialization,
compound omission fallback, host outcome reporting and graph-equivalent plan scoring
are documented in M6-POST-PILOT.md. Live pilot quality did not pass; prompt refinements
have no new real-model acceptance. Rollout remains unauthorized and default-off.
Current regression counts and environment limitations are in VALIDATION.md.


## M6 second-pilot offline correction

See [M6-FOLLOWUP-CORRECTION.md](M6-FOLLOWUP-CORRECTION.md) for original/current
scenario context, prompt refinements, three added regression contracts and exact
verification evidence. No capability authority, rollout or live-quality acceptance
was added. Both consumed pilot runs are preserved.


## M6 pilot 003 schema diagnostics — 2026-11-07

Read-only raw-field diagnostics now distinguish incomplete response objects from
partial semantic matches without changing strict parser acceptance or scores.
See [M6-SCHEMA-DIAGNOSTICS.md](M6-SCHEMA-DIAGNOSTICS.md) for the three-pilot
findings and exact offline validation. No new model-quality acceptance or rollout.


## M6 complete response-shape prompt — 2026-11-07

See [M6-COMPLETE-SHAPE.md](M6-COMPLETE-SHAPE.md): complete seven-field example,
109 focused tests and 12 desktop checks passed. Strict parsing unchanged. No live
quality acceptance or additional provider calls; next pilot requires fresh approval.


## M6 outcome regressions — 2026-11-07

See [M6-OUTCOME-REGRESSIONS.md](M6-OUTCOME-REGRESSIONS.md): observed false-verification
phrase regression and exact per-turn host calculation-state sequence checks.
Evaluation-only change; runtime truthfulness and model reliability remain unresolved.
All four original pilots and frozen holdouts remain untouched.


## M6 narrow verification-status boundary — 2026-11-12

See [M6-VERIFICATION-BOUNDARY.md](M6-VERIFICATION-BOUNDARY.md): experimental host
handling for explicit verification follow-ups, unchanged raw model review, and
offline integration/negative tests. Default remains off; broader truthfulness and
real-model quality remain unverified. No additional live calls or rollout.


## M6.1 five-turn offline acceptance — 2026-11-12

See [M61-CONTEXTUAL-REASONING.md](M61-CONTEXTUAL-REASONING.md). Seven new
regressions cover full compound state, deterministic selection, stale references,
interruption, failure followed by recovery, conversational provenance and live
admission rejection. No production code or prompt changes.

- Focused: 127 passed (16.197 seconds).
- Full: 1201 passed, 4 skipped (169.225 seconds).
- Desktop JavaScript: 12/12 passed.
- Source-only disposable copy; owner configuration and credentials excluded.
  The full run preceded a test-only strengthening of the stale-reference assertion
  and BOM/newline cleanup. Final focused suite rerun: 127/127 passed; whitespace clean.
- All twenty pilot artifacts, three frozen holdouts, main and `tatus -sb` preserved.

Offline checks establish contracts, not real-model intelligence. No new provider
contact, live approval, rollout or default-model change. Next: same-task phrasing
and ambiguity coverage, then separately approved fresh live measurement.

CAP-34 offline comparison: baseline 300/300, candidate 300/300; zero regressions.


## M6.1 phrasing and ambiguity coverage — 2026-11-12

Three new parameterized regressions exercise twelve five-turn variants: three
equivalent request sequences, six ambiguous/negated/quoted or underspecified rate
requests, and three model values differing from the owner's requested 8%.
Successful sequences require all five states. Rejected updates leave the rate at
5%; a later reset cannot erase the sequence failure. No workspace tools execute.
The scripted model supplies operations; these tests do not measure whether a real
model selects them correctly. No production code, prompt or fixture changes.

Validation: 130 focused tests passed in 15.247 seconds, including all ten M6.1
tests; desktop JavaScript 12/12 passed; diff whitespace check clean. The full
suite and CAP-34 results above belong to the preceding checkpoint and were not
rerun for this test-only addition. All twenty pilot artifacts, three holdouts and
the unrelated file retain their earlier hashes. No provider contact occurred.

Next: assess clarification quality and explicit recovery after ambiguity, keeping
host rejection distinct from task completion. Any live benchmark still requires
fresh scope/prompt fingerprints and separate provider/privacy/billing approval.


## M6.1 completion / M6.2 offline acceptance — 2026-11-12

See [M62-INTELLIGENCE-RELIABILITY.md](M62-INTELLIGENCE-RELIABILITY.md) for
changes, limitations, unsuccessful attempts and the non-contacting future proposal.

Focused: 140 passed (17.576s).
Full Python: 1214 passed, four skipped (142.439s).
CAP-34: baseline 313/313, candidate 313/313, zero regressions.
Desktop JavaScript: 12/12 passed. No native WebView2, microphone or OMEN acceptance.
Synthetic benchmark: 22 conversations / 110 turns / 110 fake adapter calls;
4 complete, 17 failed,
1 semantically unscored; four successful recoveries
remain attached to failed conversations. External calls and tool execution: zero.

No live inference, default changes or rollout. Preservation checks passed.


## M6.2 completed working-tree review — 2026-11-28

See [M62-INTELLIGENCE-RELIABILITY.md](M62-INTELLIGENCE-RELIABILITY.md) for current changes, full evidence and remaining gates.

146 focused passed; 1220 full passed, four skipped; desktop 12/12; CAP-34 319/319 each, zero regressions. 26 synthetic conversations / 138 turns / six recoveries. Original staging and protected evidence preserved; no commit, push or provider calls.


## M6.3 continuation — 2026-12-01

See [M62-INTELLIGENCE-RELIABILITY.md](M62-INTELLIGENCE-RELIABILITY.md) for production
show/explanation safeguards, goal-bound recovery, initial failures and final evidence.
157 focused passed; 1231 full passed, four skipped;
desktop 12/12; CAP-34 330/330 each with zero regressions. 32 synthetic conversations,
174 turns, 8 recovery steps. No provider contact, commit, push or staging change.
Protected evidence and main preserved; actual model reliability remains unverified.


## M6.3 execution evidence continuation — 2026-12-01

See M62-INTELLIGENCE-RELIABILITY.md for narrow execution-evidence safeguards,
provider-failure context parity, reproduced failures and limitations.
162 focused passed; 1236 full passed, four skipped;
desktop 12/12; CAP-34 335/335 each, zero regressions; 35 conversations/189 turns.
No provider contact, commit, push or staging change. Protected evidence preserved.


## M6.3 unsolicited execution claims — 2026-12-01

See M62-INTELLIGENCE-RELIABILITY.md for bounded response-aware safeguards,
raw evidence preservation, exclusions and limitations.
170 focused passed; 1244 full passed, four skipped;
desktop 12/12; CAP-34 343/343 per arm, zero regressions; 38 conversations/208 turns.
No provider contact, commit, push or staging change. Protected evidence preserved.


## M6.4 action verification — 2026-12-01

See [M64-ACTION-VERIFICATION.md](M64-ACTION-VERIFICATION.md) for exact receipt binding,
grounded tool summaries, per-step workflow outcomes, historical continuity,
additive migration, reproduced defects and limits.
248 focused passed; 1257 full passed, four skipped;
desktop 12/12; CAP-34 356/356 per arm with zero regressions.
50 scenarios / 280 turns, including twelve six-turn runtime workflow scenarios.
All twelve new expected outcomes pass; safe rejection is not model success.
Original staging, main, pilot evidence and frozen holdouts are preserved.
No provider calls, repository commit/push, new tool permissions or default enablement.
Production writes/test execution remain a next milestone, not a completed capability.


## M6.5 Project Assistant and first integration — 2026-12-02

See [M65-FIRST-INTEGRATION.md](M65-FIRST-INTEGRATION.md) for implementation,
demonstration steps, GitHub startup diagnosis, limitations and earlier failures.
Final focused integration tests: 32 passed from the actual repository path.
Full Python: 1293 run, 1289 passed, four skipped (312.208 seconds).
Desktop: 12 existing checks plus one new Project Assistant check passed; app syntax passed.
CAP-34: 388/388 per arm, zero regressions; new project/component contracts included.
The real pinned OpenJarvis SimpleAgent runs with a deterministic offline engine.
No live-model intelligence improvement is claimed. Project inspection, receipts,
approved protected checkpoints and restart recall ran through DesktopRuntime.
Patch preview and exact review approval work; patch application/tests remain disabled.
GitHub's line-18 YAML syntax defect is reproduced and corrected locally; hosted
CI remains unverified until a separately authorized push/run succeeds.
Initial test-copy/native-access failures and successful reruns are documented.
No provider call, dependency installation, commit, push, main change or owner-setting change.


## December 7, 2026 — M6.5 native acceptance

Projects and /assist passed native disposable-project approval/denial, sourced findings, protected checkpoint restart recall and exact patch-preview acceptance. Fixed approval panel retention and startup dependency race. See [acceptance evidence and limitations](M65-DESKTOP-ACCEPTANCE.md), including separate Python, desktop, CAP-34 and CI checks, the protected database discrepancy, and outstanding physical voice test. No push or merge.
