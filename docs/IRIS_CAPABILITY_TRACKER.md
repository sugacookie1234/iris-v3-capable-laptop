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
| CAP-18 | School email monitor and drafts | IN-PROGRESS | M4/M5 | Authenticated thread retrieval, draft only, reply detection |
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
| M5 Watchtower v1 | IN-PROGRESS | One real new update, no duplicates, quiet hours | Depends M1 + relevant M4 |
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


## December 7, 2026 — M6.6 UFO dry run

Default-off pinned UFO command interfaces now support exact-preview, twice-approved in-memory Notepad simulation with verified receipts. Native IRIS approval flow passed; no actual Notepad or desktop action is implemented. 18 UFO tests pass. See [scope, evidence and next work](M66-UFO-DRY-RUN.md). These changes remain separate from the M6.5 commit.


## M6.7 acceptance — December 8, 2026

### Approved project execution

Real one-file disposable copy/edit/check is available through Projects and `/assist`. Original projects remain read-only. The fixed registry supports JSON equality and Python syntax checks without executing project code or shell commands. Exact approval, stale-file identity/hash checks, single-use operation identity, retained partial outputs, ActionHistory verification and protected checkpoint recall are covered. The retained synthetic demonstration produced receipt `73bb4c2c-1a17-4941-840a-ac589aa8a852` and matching output hash `ecf59a2696ca44a417e20e2a7eabb1b26e82c779f8546bea354a2cc80e8e1eed`; source bytes remained unchanged. Its approvals were driven by an explicit test harness, not native UI acceptance.

Two earlier retained demonstration attempts stopped during inspection because the harness approval callback omitted the runtime's second positional argument. No edits executed in those attempts. The corrected callback accepted the existing signature; production permission handling was unchanged.

### Python regression

Final full suite: **1336 passed, 4 skipped (1340 run)**. Focused boundary/fresh-checkout run: **53 passed**. Earlier integration run: 76 passed before three additional interruption tests. The eight workflow diagnostics passed with unchanged deadlines.

The first M6.7 full run took 81,294.183 seconds and failed four workflow assertions, including explicit TIMEOUT versus expected handler failure. Windows Power-Troubleshooter recorded sleep at 2026-12-08 01:41:11 UTC and wake at 2026-12-09 00:10:27 UTC, accounting for almost all of that elapsed time. The run is retained as invalid acceptance evidence. The resumed full run above passed. This establishes the interruption of this run; the older December 4 intermittent failure still lacks a retained per-step failure code and cannot be conclusively attributed. Assertions and timeout limits were not weakened.

### Desktop JavaScript

**14 checks passed**, plus application/Projects syntax. Updated Projects coverage verifies the execution preview/approval command wiring. No native application, Chrome, microphone, double-clap or physical hardware acceptance was performed in M6.7.

### CAP-34

# IRIS offline evaluation

Gate: PASS
- baseline: 435/435 contract cases passed
- candidate: 435/435 contract cases passed
- Regressions: 0

Reviewed memory adds a coverage caution but does not change the executable plan. No task-correctness improvement is demonstrated. No learned behavior is promoted.

Deterministic routing, plan validation, local source research, interruption and memory contracts. No live web research, LLM reasoning-quality score or commercial evidence.

### UFO simulated actions

Typed target identity and exact open/replace_text/read_back proposals wrap the real pinned UFO command component. Structured simulated step states and observation validation pass; live adapter construction is denied. These are not real Windows observations.

### Model Lab

Versioned offline adapter, opt-in fixture route, disabled research registry, reviewed dataset/schema validation and duplicate/cross-split rejection are implemented. CLI validated three new synthetic examples across train/validation/test. No weights, training, real inference or production-default changes. Exact-match fixture scores are not reasoning or host safety scores.

### GitHub CI

**Hosted Windows checks passed** for `888617cc08b7934f40b7dd2f95d46f3f92e71ed3`: [run 47964240010](https://github.com/sugacookie1234/iris-v3-capable-laptop/actions/runs/47964240010), including full Python and all desktop steps. This commit contains only the separately approved two-line fresh-checkout fixture fix on top of M6.5. It does not include uncommitted M6.6/M6.7 code. The first hosted run 47962680513 failed that fixture after successfully parsing the repaired YAML.

### Preservation and diff

All **2535 protected hashes unchanged** from the M6.7 baseline, including the three previously changed databases. Their older attribution remains unresolved; no contents were copied into fixtures, migrated, restored or cleaned. Main, original empty staging, saved evidence and unrelated `tatus -sb` remain preserved. `git diff --check` passed. M6.6/M6.7 remains uncommitted and unpushed.

### Scope and next work

See [M6.7 implementation and limits](M67-AUTONOMOUS-EXECUTION.md) and [M7 Model Lab roadmap](M7-MODEL-LAB-ROADMAP.md). Next implementation priorities are isolated project-script execution, stronger operation journaling, multi-file changes, real-model planning evaluation and a separately reviewed live Windows broker. All physical OMEN/voice tests remain postponed as requested.


## M6.8 — December 9, 2026

Approved multi-file disposable transactions now validate all sources, stage coordinated replacements, publish a complete project, journal partial outcomes and support exact approved restart recovery. Separately approved trusted offline subprocess checks bind executable, argv, cwd, runner hash and all file revisions; Job Objects bound processes, time, memory and output. Strong arbitrary-code isolation is not established, so project scripts and installs remain unavailable. Existing Projects UI, ActionHistory result-digest binding and protected checkpoint continuity are integrated.

Python: **1366 passed, 4 skipped**; expanded focused: 115 passed; final destination/security: 36 passed. Desktop: 14 checks passed. CAP-34: 464/464 per arm, zero regressions. Retained demonstration verified two-file application, separate tests, restart recall and recovery from interrupted publication. All 2535 protected hashes match baseline; HEAD/main/staging/unrelated file unchanged. No commit/push/merge. No Chrome/native hardware/voice/UFO-live/provider acceptance claimed.

See [M6.8 implementation, evidence and limits](M68-MULTIFILE-EXECUTION.md). Disk pressure and initial runner/test failures are preserved in the logs, not suppressed.


## M6.9 — December 12, 2026

Connected natural project entry, separately consented typed model proposals, exact guided disposable changes/checks and restart recall. Repaired missing public host explanations in optional working context and removed the immortal oldest-topic anchor. Existing natural Calculator routing already worked; denial/approval/receipts and system-state reads were checked with a fake Windows adapter.

Validation: 1375 Python passed, 4 skipped; 101 expanded focused and 9 final guard checks passed; 14 desktop checks passed; CAP-34 473/473 per arm, zero regressions. Twelve scripted evaluation tasks/23 turns passed fixture expectations, with zero external calls. Real model quality and human usefulness are unverified. All 2535 protected hashes, original staging/index and main unchanged. No commits/pushes/default changes. Recommend authorized local benchmarking before targeted reasoning changes or any fine-tuning.

See [M6.9 report and pilot scope](M69-REAL-USE-READINESS.md) and [owner checklist](M69-OWNER-CHECKLIST.md). Native UI/hardware/voice acceptance remains postponed.


## M7.0 — December 13, 2026

Added an explicit no-contact-by-default local Model Lab evaluation CLI with 24 newly authored synthetic scenarios and 49 turns. It records actual model replies and exact request/configuration fingerprints when separately selected, never executes proposals, and leaves semantic context/honesty scoring for human review. Repaired misleading Projects model-sharing wording. No runtime or weights installed, inference performed, training started or production defaults changed. Chrome and native IRIS/microphone were untouched.

Final Python retry: **1383 passed, 4 skipped (1387 run)**; focused benchmark: **8 passed**, including a real loopback slow-response deadline check. Desktop: **14 JavaScript checks passed**, plus app/Projects syntax. Protocol fixtures are not model intelligence. Earlier full run used the pre-final benchmark snapshot and passed 1382 with 4 skipped. The first final-snapshot run failed one existing automation approval test with a recorded worker timeout; 19 isolated automation/workflow checks then passed, and the unchanged final suite passed on retry without a concurrent preservation hash scan. Root cause remains unproven; no deadline or assertion was weakened. All runs are retained. CAP-34 was not rerun for this isolated evaluator/text change; the prior M6.9 result remains 473/473 per arm, zero regressions, and is not new M7 evidence.

The final retry spanned the overnight gap and reported 61791.458 seconds elapsed. This is not a performance measurement.

All 2535 protected hashes, HEAD/main, exact original index/staging and unrelated file unchanged. Source-only full-test manifest matches final implementation. No commit/push/merge; no new hosted CI claim.

Local model status: **UNTESTED**. Hardware inventory found i7-8650U, about 7.88 GiB RAM, UHD 620 and no suitable installed runtime/weights in checked locations. Proposed separately approved experiment: portable llama.cpp b12977 CPU plus pinned Qwen3.5-2B Q4_K_M, about 1.31 GB download on D:, short context and no production tools. Current free RAM is insufficient for a comfortable run while other apps remain active. Keep deterministic routing; defer fine-tuning until actual outputs justify it.

See [M7.0 publication assessment, hardware, reproducible benchmark, exact download proposal and decision](M70-MODEL-BENCHMARK.md). Native desktop/physical hardware acceptance, real model quality and first-token/peak-memory measurements remain unverified.


## M6.10 — December 13, 2026

Default-off real scratch-note pilot added to Projects and explicit `/notepad` commands. Exact owner approval binds new file, fixed executable/hash and text; the host verifies file bytes and the launched process's native editor text. No keystrokes, clipboard, existing-window attachment or model authority. Cancel/disable revokes authority; partial effects may remain for manual cleanup. Classic Windows 10 builds 19041–19045 only; packaged Windows 11 Notepad is blocked before effects. **Live/hardware acceptance PENDING**, not established by mocked adapter tests.

See [M6.10 scope, safety boundary and exact manual acceptance](M610-FIRST-WINDOWS-CONTROL.md). Local model experimentation/downloads/inference/fine-tuning are paused until IRIS runs on the HP OMEN; prior M7.0 proposed next steps are deferred. No commit, push or merge.


### M6.10 final validation

- Full isolated Python run: **1394 passed, 4 skipped (1398 run)** in 262.686 seconds; unchanged implementation. Focused pilot/UFO/Windows controls/foundations: **52 passed**. Desktop: **15 checks passed**, plus app/Projects syntax. All desktop launches and observations in new tests were fakes; live/hardware acceptance remains pending.
- First full run: 1398 run, 152 errors, 4 skipped. Existing tests could not create Git fixtures with `missing config value GIT_CONFIG_VALUE_0` from inherited process configuration; evaluation tests also lacked HEAD metadata in the initial source-only copy. The second run used copied Git metadata and process-local `GIT_CONFIG_COUNT=0`, but 78 evaluation checks still failed because Git rejected the disposable copy under the different Windows test account. The final run used a process-only `safe.directory` entry for exactly the test copy; its child-process HEAD lookup was verified before running the suite. No owner Git configuration, source code, assertion or deadline was changed to obtain the pass. All three logs are retained. Restricted file-handle/Node-access failures are also documented in the milestone report.
- Existing M7.0's earlier automation timeout remains historical unresolved evidence; this pass does not establish its cause. No new hosted CI, real-model quality, native UI or hardware acceptance is claimed.
- Preservation checks and exact milestone-only diff: `D:\I.R.I.S\m610-validation`. Full model installation remains untouched; all model work is paused until IRIS is running on HP OMEN. No source commit/push/merge.


## M6.11 — Windows productivity sprint (final validation December 14, 2026)

Three approval-gated workflows now share Projects, deterministic chat routing and durable host receipts: UIA-based modern Notepad document editing/save/readback, bounded Calculator button/result verification, and restricted Shell/Explorer navigation plus file metadata. The existing Project Assistant can inspect an approved README, prepare a disposable copy, and hand it into these workflows. Review-and-run buttons preserve exact digest binding internally; no digest entry is required. Completed and attempted steps, identity and result hashes are retained; restart does not restore authority.

**Live Windows 11 acceptance remains pending.** Real temporary-file copy/search and host receipt flows were exercised; application interactions used controlled/simulated adapters. Installed Windows PowerShell 5.1 UIA types, constructors and broker syntax passed offline checks without window inspection. Unsupported providers/locales, ambiguous targets and existing Calculator processes fail closed. The old M6.10 classic adapter remains gated and unchanged.

Final Python: **1409 passed, 4 skipped (1413 run)**. Desktop: **16 checks passed**, plus app/Projects syntax. Focused before final background-Calculator safeguard: 55 passed; the safeguard and its fixture are covered by the final full run. CAP-34: **473/473 baseline, 473/473 candidate; zero regressions**. The earlier unchanged pre-safeguard full run also passed 1409 with 4 skipped, and CAP-34 passed 473 per arm. Final gates were rerun after the safeguard; earlier logs are retained. These counts establish contracts, not physical desktop or model reasoning quality.

See [implementation, exact owner demonstration and live limitations](M611-WINDOWS-PRODUCTIVITY.md). Evidence: `D:\I.R.I.S\m611-validation`. All local model work remains paused until IRIS runs on HP OMEN. No live desktop operation, Chrome interaction, model download/inference/training, microphone or system-setting change; no commit, push or merge.

The first final-snapshot rerun on December 14 was interrupted by a full C: drive and is not counted as a pass. Only this sprint's generated test copy/evidence were moved to D:, and subsequent test TEMP/TMP and logs were directed to D:. No owner files were deleted; the disk recovery itself changed no implementation, assertions or deadlines, and the interrupted log is retained. The earlier pre-safeguard full pass remains historical evidence; the final D: run supplies the final result.

The first D: recovery run passed 1409 tests with 4 skipped. A final review then added rejection of hard-linked files before reading/editing disposable documents; the existing containment test was extended without adding synthetic cases. The final Python, desktop and CAP-34 gates were run again on the final source after that safeguard. All earlier logs remain retained.

### 2026-12-19 Phase 1 multi-step tool loop (Claude)

Date: 2026-12-19
Capability IDs: CAP-02, CAP-21, CAP-32
PR / commit: branch `phase1/agent-loop` (commit with subject `[Claude] Add bounded multi-step tool loop`)
Status before -> after: unchanged (IN-PROGRESS / REPO-REPORTED); automated tests only
Code paths changed: `iris/brain/engine.py` (`_run_tool_loop`, `_loop_call`, token limits), `iris/desktop/runtime.py` (`_ask_approval`)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1422 run, OK (4 skipped); `node --check` on desktop checks and web scripts passed
Live/manual test + device/provider: none; no provider contacted
Privacy/cost/permission impact: up to 5 tool steps / 8 calls per message; record-changing tools only in step 1 and always owner-approved (standing permission no longer covers conversational changes); free default model unchanged, no paid service enabled
Unresolved limitations: real-model planning quality unmeasured; tool choice still keyword-gated
Next action: owner-approved live check with the free model; then model-chosen tool routing. See [PHASE1-AGENT-LOOP.md](PHASE1-AGENT-LOOP.md)

### 2026-12-19 Phase 1 tool loop live check (Claude)

Date: 2026-12-19
Capability IDs: CAP-02, CAP-32
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Record live check of the tool loop`)
Status before -> after: unchanged; one owner-approved live run, not LIVE-VERIFIED (no OMEN, no voice)
Code paths changed: `iris/brain/engine.py` (blocked-change message names the tool), `scripts/live_loop_check.py` (new)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1422 run, OK (4 skipped)
Live/manual test + device/provider: Dell dev laptop; OpenRouter `nvidia/nemotron-3.5-lightning:free`; 6 synthetic scenarios, all behaved as designed (chained reads, approved first-step change, injection refused, change after a read blocked); one transient HTTP 502 retried
Privacy/cost/permission impact: synthetic temporary data only; free model; no real records touched
Unresolved limitations: single run, small sample; planning reliability across phrasings unmeasured
Next action: model-chosen tool routing. See [PHASE1-AGENT-LOOP.md](PHASE1-AGENT-LOOP.md)

### 2026-12-19 Model-chosen routing, test usage isolation, Claude Code MCP brain (Claude)

Date: 2026-12-19
Capability IDs: CAP-02, CAP-05, CAP-09, CAP-29, CAP-31
PR / commit: branch `phase1/agent-loop`, commits `35a6ff2`, `1b47801`, `3940f0c`
Status before -> after: unchanged (automated tests plus a small live run; not LIVE-VERIFIED)
Code paths changed: `iris/brain/engine.py` (`declines_tools`, `reads_only`, open read-only tools), `iris/obsidian.py` (search description), `iris/mcp_server.py` (new), `.mcp.json` (new), `tests/usage_isolation.py` (new)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1431 run, OK (4 skipped)
Live/manual test + device/provider: Dell dev laptop; OpenRouter free model; indirect "what's on my plate" 2/2, small talk without tools 5/5, declined tools 2/2, vague supplier lookup 0/5. MCP server not yet exercised from a live Claude Code session
Privacy/cost/permission impact: tests no longer consume the owner's provider budget (12 of 13 entries per run removed); MCP mode relies on Claude Code's per-call prompt for approval and has no "no change after read" block; no paid service enabled
Unresolved limitations: free model skips vague note lookups; one usage entry per full test run remains; MCP has no voice/HUD
Next action: owner tries IRIS tools in a new Claude Code session; then meaning-based memory search. See [PHASE1-AGENT-LOOP.md](PHASE1-AGENT-LOOP.md) and [CLAUDE-CODE-BRAIN.md](CLAUDE-CODE-BRAIN.md)

### 2026-12-19 Phase 1 completion: meaning search, brain context, change-first, standby fixes (Claude)

Date: 2026-12-19
Capability IDs: CAP-04, CAP-05, CAP-06, CAP-07, CAP-09
PR / commit: branch `phase1/agent-loop`, commits `637ecee`, `69fc177`, `93a8422`, `333cac2` and the list-fallback/paging commit
Status before -> after: unchanged (automated tests plus small live runs; not LIVE-VERIFIED)
Code paths changed: `iris/memory/embeddings.py` (new), `iris/memory/retrieval.py`, `iris/obsidian.py`, `iris/brain/engine.py`, `iris/tasks/tools.py`, `iris/goals/tools.py`, `iris/voice/clap.py`, `iris/desktop/clap_listener.py`, `web/standby.js`
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1487 run, OK (4 skipped); 17 desktop checks pass
Live/manual test + device/provider: Dell; OpenRouter free model; synthetic data: vague supplier question answered from notes 3/3 (was 0/5), requested change created 3/3, vague task question 3/3 after list fallback (0/3 before). Standby fixes (stand-by phrasing, clap-length limit, real clock) not yet confirmed by the owner live
Privacy/cost/permission impact: one owner-approved 90 MB model download (Apache-2.0) to .local; all embedding local; no paid service
Unresolved limitations: small English embedding model; clap-length limit tuned on synthetic levels; pane voice still on hold
Next action: owner chooses Phase 2 (calendar/Gmail) or Phase 3 (finances). See [MEMORY-SEARCH.md](MEMORY-SEARCH.md) and [PANE-VOICE.md](PANE-VOICE.md)

### 2026-12-20 Phase 2 step 1: calendar via private iCal link (Claude)

Date: 2026-12-20
Capability IDs: CAP-17
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Read the owner's calendar through a private iCal link`)
Status before -> after: CAP-17 DESIGNED -> IN-PROGRESS (automated tests and synthetic live run; owner's real calendar not yet connected)
Code paths changed: `iris/calendar_sync.py` (new), `iris/calendar.py` (tomorrow/date periods, DURATION, CR handling), `iris/terminal.py`, `iris/desktop/runtime.py`, `iris/mcp_server.py`, `iris/desktop/setup.py`, `iris/brain/engine.py` (no listing unretrieved records)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1499 run, OK (4 skipped)
Live/manual test + device/provider: Dell; OpenRouter free model; synthetic calendar: "what's on my calendar tomorrow?" 0/3 -> 3/3 after adding `period: tomorrow`
Privacy/cost/permission impact: owner-supplied private link stored encrypted (DPAPI), never logged; local copy drops descriptions, attendees and links; read-only; no paid service
Unresolved limitations: requires the owner to paste the link; one calendar only; no writes (by design)
Next action: owner sets the link with `python -m iris.calendar_sync --set-link`; then Gmail (read/draft) or finances. See [CALENDAR.md](CALENDAR.md)

### 2026-12-20 Claude Code edition: free services only (Claude)

Date: 2026-12-20
Capability IDs: CAP-04
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Keep the Claude Code edition on free services only`)
Status before -> after: unchanged (automated tests; owner live check pending)
Code paths changed: `iris/claude_edition.py` (`FREE_ONLY` overrides), `iris/desktop/runtime.py` (`IRIS_WEB_SEARCH`), `iris/desktop/server.py` (`IRIS_TTS_PROVIDER=device`, status flag), `web/app.js` (device voice without a Fish error), `claude-iris/CLAUDE.md` (never offer permission changes; nothing that costs money), `claude-iris/README.md`
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1514 run, OK (4 skipped); 17 desktop checks pass
Live/manual test + device/provider: before the change, the owner's 2026-12-20 Claude-edition voice session made Fish ASR and TTS requests on every turn (provider usage log); Fish's free period reportedly ended 30 Nov 2026. Not yet re-run live after the change
Privacy/cost/permission impact: removes Fish Audio, OpenRouter web search and Twilio SMS from the Claude edition; original IRIS settings unchanged (new settings default to previous behaviour)
Unresolved limitations: Windows voice is plainer than Fish; local Whisper on the Dell CPU may be slower than Fish ASR; the original IRIS still uses Fish with the saved key; Claude replies still take 2-16 s (Opus thinking, tool round trips)
Next action: owner tries voice in the Claude edition; then speed changes (warm start, lower effort, no built-in file tools, shorter spoken replies)
### 2026-12-20 Claude Code edition: Fish voice back on (Claude)

Date: 2026-12-20
Capability IDs: CAP-04
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Bring back the Fish voice in the Claude Code edition`)
Status before -> after: unchanged (automated tests; owner live check pending)
Code paths changed: `iris/claude_edition.py` (`FREE_ONLY` no longer blanks the Fish key or forces the device voice), `tests/test_claude_edition.py`, `claude-iris/README.md`
Automated test command + count: see the commit; full suite and 17 desktop checks
Live/manual test + device/provider: not yet run live
Privacy/cost/permission impact: owner decision: Fish speech uses the owner's plan of 800 credits a month; recognition stays local to save credits; web search and SMS stay off. When credits run out, Fish refuses and the window speaks with the Windows voice
Unresolved limitations: credit use per reply not measured; long replies use more credits
Next action: owner tries voice; then speed changes
### 2026-12-20 Claude Code edition: faster replies (Claude)

Date: 2026-12-20
Capability IDs: CAP-04
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Speed up the Claude Code edition`)
Status before -> after: unchanged (automated tests plus a live timing run; owner check pending)
Code paths changed: `iris/claude_code/session.py` (`--effort`, `--tools`, `warm()`), `iris/claude_edition.py` (low effort, no built-in tools, background warm-up), `claude-iris/CLAUDE.md` (short spoken replies), `scripts/claude_speed_check.py` (new), `tests/test_claude_edition.py`
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1517 run, 1 failure in `test_workflows` under load that passed twice on re-run; 17 desktop checks pass
Live/manual test + device/provider: Dell; Claude Code 2.1.325 on the owner's subscription; owner's real data, read-only questions. Opus default -> Opus low effort, no built-in tools, warm-up: first reply 26.9 s -> 2.7 s, tasks and goals 7.3 s -> 5.0 s (3.7 s in another run), Notion calendar 12.0 s -> 8.6 s, short reply 2.2 s -> 2.0 s. Sonnet low was similar (7.7 s Notion), so Opus stays
Privacy/cost/permission impact: warm-up uses one small message of the owner's Claude subscription per launch; no new permissions (built-in tools removed, allow-list unchanged)
Unresolved limitations: Notion lookups are still the slowest (large results); speech starts only after the whole reply; short-reply rule not yet checked by the owner
Next action: owner tries it; possible next step is speaking the first sentence while Claude is still writing
### 2026-12-20 Calendar fixes from the owner's real feed (Claude)

Date: 2026-12-20
Capability IDs: CAP-17
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Read Google's Sunday week start and drop ended calendar series`)
Status before -> after: CAP-17 IN-PROGRESS (unchanged; owner's link set, but it points to a calendar with no current events)
Code paths changed: `iris/calendar.py` (any WKST; week counting from WKST), `iris/calendar_sync.py` (drop series ended before the window or starting after it), `tests/test_calendar.py`, `tests/test_calendar_sync.py`, `docs/CALENDAR.md`
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1519 run, OK (4 skipped)
Live/manual test + device/provider: owner's real feed, 322 events: before, listing raised "Unsupported recurrence frequency or week start" (22 events with WKST=SU) and the local copy held 192 ended series and no current events; after, listing works, the feed's newest one-off event is October 2026 and every series ended by May 2026, so today/tomorrow/7 days correctly show 0 events
Privacy/cost/permission impact: none; only counts by month were inspected, no titles printed
Unresolved limitations: one calendar link only; the owner's current events (sleep/wake blocks, finals) are on a different calendar; one unreadable event still blocks the whole calendar by design
Next action: owner sets the secret link of the calendar that holds current events, or IRIS gains support for several links
### 2026-12-20 Several calendar links, merged (Claude)

Date: 2026-12-20
Capability IDs: CAP-17
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Read up to five calendar links as one schedule`)
Status before -> after: CAP-17 IN-PROGRESS (unchanged; owner's second link not yet set)
Code paths changed: `iris/calendar_sync.py` (`setting_name`, `configured_links`, merged `slim`/`sync`, `--set-link N`, `--remove-link N`, `--list`), `iris/desktop/runtime.py` and `iris/mcp_server.py` (sync every link; the tools server previously would have overwritten the copy with calendar 1 only), `iris/terminal.py` (any link enables the synced calendar), `tests/test_calendar_sync.py`, `docs/CALENDAR.md`
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1525 run, OK (4 skipped)
Live/manual test + device/provider: owner's calendar 1 still syncs (`--list` shows 1); merge tested on synthetic feeds only
Privacy/cost/permission impact: links stored encrypted per number, never printed (`--list` shows numbers only, errors name the calendar number); a failing calendar keeps the previous copy rather than showing a schedule with a calendar missing
Unresolved limitations: events do not record which calendar they came from; size limit (63 KB) is shared by all calendars; setup.bat still asks only for calendar 1
Next action: owner adds the calendar holding the sleep/wake blocks with `--set-link 2`
### 2026-12-20 Calendar: edited occurrences and off-day starts (Claude)

Date: 2026-12-20
Capability IDs: CAP-17
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Read edited occurrences of repeating calendar events`)
Status before -> after: CAP-17 IN-PROGRESS (owner's real calendars now list correctly; not yet confirmed in the IRIS window)
Code paths changed: `iris/calendar.py` (`RECURRENCE-ID` overrides replace series occurrences; DTSTART off BYDAY allowed), `tests/test_calendar.py`, `docs/CALENDAR.md`
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1528 run, OK (4 skipped)
Live/manual test + device/provider: owner's calendars 1 and 2 merged (185 of 842 events kept): before, listing raised "Unsupported recurrence exceptions", then "DTSTART must match BYDAY"; after, today 4, tomorrow 3, next 7 days 13 events, matching the owner's Notion Calendar week read earlier (finals block, holiday period from 24 Dec, wake 07:00 Tue-Fri and 06:30 Sat, sleep 23:00)
Privacy/cost/permission impact: none
Unresolved limitations: `RDATE`, `EXRULE` and `RANGE=THISANDFUTURE` still fail closed; events do not show their calendar's name
Next action: owner adds calendar 3 with `--set-link 3`
### 2026-12-20 Calendar 3, long ranges and schedule questions (Claude)

Date: 2026-12-20
Capability IDs: CAP-17, CAP-05
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Answer schedule questions from the right day of the calendar`)
Status before -> after: CAP-17 IN-PROGRESS (three real calendars merged and answered correctly in a live run; not yet confirmed by the owner in the window)
Code paths changed: `iris/calendar.py` (truncation instead of failure over 100 occurrences, `day`/`today`, `schedule_read_call`, `list_events_for_tool`), `iris/brain/engine.py` (host looks up schedule questions first), `tests/test_calendar.py`, `tests/test_schedule_questions.py` (new), `docs/CALENDAR.md`
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1533 run, OK (4 skipped); 17 desktop checks pass
Live/manual test + device/provider: Dell; OpenRouter `nvidia/nemotron-3.5-lightning:free`; owner's three calendars (189 of 903 events kept; calendar 3 = ENGLISH 9, 4 events in the window). Before: "When do I wake up on Saturday?" -> "I don't have a configured wake-up schedule"; weekdays wrong ("Thu Dec 25"); sleep read as "4:00 AM to 12:00 PM". After: Saturday 06:30 wake-up, correct weekdays and local times, holiday to 10 January; 31-day listing returns 100 of 134 marked truncated
Privacy/cost/permission impact: free model only; calendar data goes to the same provider as before; read-only
Unresolved limitations: the free model still embellishes (guessed the train's purpose); schedule questions with no day word ("when do I usually sleep?") are left to the model; events do not name their calendar
Next action: owner tries calendar questions in the window; then Phase 2 Gmail or Phase 3 finances, or faster spoken replies
### 2026-12-20 Email: several accounts, read and draft only (Claude)

Date: 2026-12-20
Capability IDs: CAP-18
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Read the owner's email accounts and save approved drafts`)
Status before -> after: CAP-18 DESIGNED -> IN-PROGRESS (automated tests against a fake IMAP server; no real mailbox yet)
Code paths changed: `iris/mail.py` (new: accounts, IMAP search/read/draft, tools, `python -m iris.mail`), `iris/terminal.py` (config `mail_accounts`, tool registration, context), `iris/brain/engine.py` (mail tools gated; draft-first for reply orders), `iris/desktop/runtime.py`, `iris/desktop/capabilities.py`, `tests/test_mail.py` (new), `docs/EMAIL.md` (new)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1546 run, OK (4 skipped); 17 desktop checks pass
Live/manual test + device/provider: none yet; owner sets up accounts with `--set-account N`
Privacy/cost/permission impact: free (IMAP, Python standard library, no downloads); app passwords stored encrypted (DPAPI), never printed; read-only fetches; drafts need approval; no sending code; email text reaches the model provider when IRIS answers about it (free OpenRouter models may log prompts)
Unresolved limitations: Microsoft 365 school mail needs OAuth (not built); school Google depends on the school allowing app passwords; inbox only (not other folders); no monitoring of new mail yet (Watchtower)
Next action: owner adds personal Gmail; then Microsoft OAuth sign-in and "did X reply?" checks
### 2026-12-20 Security review: leak guard, clean environments, lockdown protocol (Claude)

Date: 2026-12-20
Capability IDs: CAP-04, CAP-17, CAP-18
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Guard secrets from leaving and add a lockdown protocol`)
Status before -> after: unchanged statuses; security controls added (automated tests)
Code paths changed: `iris/security/guard.py` and `iris/security/__main__.py` (new), `iris/brain/providers/openai_compatible.py`, `iris/desktop/server.py`, `iris/desktop/recognition.py`, `iris/mail.py`, `iris/calendar_sync.py` (outgoing guard / lockdown check), `iris/desktop/browser.py`, `iris/integrations/notepad_pilot.py`, `iris/integrations/ui_automation.py`, `iris/desktop/notification_alerts.py`, `iris/voice/fish_audio.py` (clean environments), `iris/local_config.py`, `iris/desktop/runtime.py` (register secrets), `iris/desktop/commands.py` ("lock down", "security status"), `iris/mcp_server.py` (no changes without the owner), tests (`test_security_guard.py` new; `test_mcp_server.py`, `test_claude_edition.py`, `test_desktop_app.py` updated), `docs/SECURITY_PROTOCOLS.md` (new)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1558 run, OK (4 skipped)
Live/manual test + device/provider: `python -m iris.security --status` on the Dell -> lockdown off, 0 incidents; git history scanned clean of real keys; BitLocker reported off on C: and D:
Privacy/cost/permission impact: removes a path where Claude Code in auto mode could change owner records; no new services; free
Unresolved limitations: BitLocker off (owner action); a calendar secret link sits in a Claude Code transcript (owner should reset it); free model providers may log prompts; guard knows only saved secrets
Next action: owner turns on BitLocker and resets the shared calendar link; choose a free alert channel for phone notifications
### 2026-12-21 Free calls to the owner's phone (Claude)

Date: 2026-12-21
Capability IDs: CAP-04
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Let IRIS call the owner's phone for free`)
Status before -> after: new capability, IN-PROGRESS (automated tests; not yet on a real phone)
Code paths changed: `iris/call/` (new: `service.py`, `__main__.py`), `iris/phone/assistant.py` (`allow_search`), `iris/desktop/commands.py` ("call me"), `iris/security/guard.py` (ntfy topic and PINs are secrets), `tests/test_call.py` (new), `docs/CALLS.md` (new)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1565 run, OK (4 skipped); 17 desktop checks pass; call page script passes `node --check`
Live/manual test + device/provider: none yet; needs ntfy and Tailscale on the owner's phone and laptop
Privacy/cost/permission impact: free (ntfy public server, Tailscale personal plan); ring alerts carry no personal data; call page only via the owner's Tailscale login and a one-time link; isolated assistant with no tools or paid search; no transcript stored
Unresolved limitations: hold-to-talk, not continuous conversation; laptop must be awake and online; IRIS only calls when asked ("call me") until monitors (Watchtower) decide when something is worth a call; page not yet seen on a phone
Next action: owner installs ntfy and Tailscale and runs `python -m iris.call setup`
### 2026-12-21 Watchtower v1: awaited email replies (Claude)

Date: 2026-12-21
Capability IDs: M5, CAP-18
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Watch for awaited emails and alert the owner once`)
Status before -> after: M5 NOT STARTED -> IN-PROGRESS (automated tests; no real inbox yet)
Code paths changed: `iris/watch.py` (new), `iris/mail.py` (`sender` filter), `iris/call/service.py` (alert kinds call/missed/notice), `iris/terminal.py`, `iris/brain/engine.py` (watch tools gated; watch_create first), `iris/desktop/runtime.py` (background Watchtower), `iris/desktop/commands.py` ("what's new"), `tests/test_watch.py` (new), `docs/WATCHTOWER.md` (new)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1574 run, OK (4 skipped); 17 desktop checks pass
Live/manual test + device/provider: none yet (needs an email account and, for calls, ntfy + Tailscale)
Privacy/cost/permission impact: free; read-only mail checks every 10 minutes while IRIS runs; watches need approval; alerts carry no personal data; lockdown stops checks
Unresolved limitations: email only (no web pages, releases or prices yet); runs only while the laptop is awake with IRIS open; sender matching is by name or address as the mail server matches it
Next action: owner adds an email account and tries "watch for a reply from ... and call me"
### 2026-12-21 Job search and applications tracker (Claude)

Date: 2026-12-21
Capability IDs: CAP-04
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Search remote jobs and track applications`)
Status before -> after: new capability, IN-PROGRESS (automated tests; feed probed live once)
Code paths changed: `iris/jobs.py` (new), `iris/terminal.py` (register jobs tools), `iris/brain/engine.py` (job tools only for job messages; `jobs_track` first for "I applied…"), `tests/test_jobs.py` (new), `docs/JOBS.md` (new)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1589 run, OK (4 skipped); 17 desktop checks pass
Live/manual test + device/provider: Remotive public API probed 2026-12-21 (HTTP 200, listings returned); Arbeitnow 200; The Muse 404. Not yet tried through the IRIS window
Privacy/cost/permission impact: free; one listing download at most every 6 hours and 4 times a day (Remotive's guidance), search words stay on the laptop; results credit and link to Remotive; recording applications needs approval
Unresolved limitations: remote jobs only (Remotive); no CV or cover-letter drafting yet; job-alert emails not parsed into the tracker; interview dates not added to the calendar
Next action: owner tries "find me python internships" and "I applied to …"; then CV and cover-letter drafts in the vault
### 2026-12-21 Smarter IRIS: model benchmark, pronouns, date facts, About me (Claude)

Date: 2026-12-21
Capability IDs: CAP-04, CAP-05
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Understand pronouns, dates and the owner; add a model benchmark`)
Status before -> after: unchanged statuses; scored live benchmark added
Code paths changed: `iris/brain/engine.py` (`grounded_title`, `date_facts`, `_owner_profile`), `scripts/model_benchmark.py` (new), `tests/test_understanding.py` (new), `docs/MODEL_BENCHMARK.md` (new); owner's vault note `IRIS/About me.md` created as a template (not in git)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1596+ run, OK
Live/manual test + device/provider: Dell; OpenRouter free models on synthetic data: nemotron-3.5-lightning 7/11 -> 10/11 after the fixes (median 2.7 s); nemotron-3.5-super-vl 9/11 -> 10/11 (median 8.1 s, best manner); glm-5.3, gemma-4-31b, intellect-4 returned HTTP 429 throughout; nemotron-3-ultra returned HTTP 400
Privacy/cost/permission impact: free models only, synthetic data; About me note stays in the owner's vault
Unresolved limitations: manner still weak on lightning; 429 models untested; benchmark has 11 cases only
Next action: owner chooses speed (lightning) or manner (super); owner fills in About me
### 2026-12-22 Mail tested over a real IMAP connection; three wire bugs fixed (Claude)

Date: 2026-12-22
Capability IDs: CAP-07 (email)
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Test mail over a real IMAP socket and fix three wire bugs`)
Status before -> after: email unchanged (still not live-tested with the owner's accounts); offline coverage now includes the wire protocol
Code paths changed: `iris/mail.py` (`_uid_search`, `_parse_fetch`, search error handling), `tests/imap_server.py` (new local IMAP4rev1 server), `tests/test_mail_wire.py` (new, 10 tests)
Automated test command + count: `.venv\Scripts\python.exe -m unittest tests.test_mail_wire tests.test_mail tests.test_watch` -> 32 OK; full suite below
Live/manual test + device/provider: Dell; a synthetic local server on 127.0.0.1 with the real imaplib client, no TLS, no real accounts
Bugs found and fixed: (1) a search with non-ASCII text (e.g. "Réservation", accented names) crashed with UnicodeEncodeError; it is now sent as a UTF-8 literal with CHARSET UTF-8, and a second non-ASCII criterion is applied locally; (2) servers that send FLAGS after the message body made every message look unread; (3) a dropped connection or BAD reply mid-search escaped as a raw imaplib error instead of a clear per-account problem
Privacy/cost/permission impact: none; the test server refuses STORE/EXPUNGE/COPY/MOVE, and the tests confirm IRIS never sends them
Unresolved limitations: no TLS or OAuth in the harness; Gmail X-GM-RAW is only exercised by the fake
Next action: owner adds a mail account for a live check
### 2026-12-22 Owner setup script, pre-started tool workers (Claude)

Date: 2026-12-22
Capability IDs: CAP-04, CAP-07, phase 2 live-readiness
PR / commit: branch `phase1/agent-loop` (`45656e2` tool workers; subject `[Claude] Add the owner setup script` for the rest)
Status before -> after: unchanged statuses; live checks available to the owner
Code paths changed: `iris/tools/executor.py` (`_Spare`), `iris/desktop/app.py`, `iris/owner_setup.py` (new), `README.md`, `tests/test_tool_prewarm.py`, `tests/test_owner_setup.py`
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> all OK
Live/manual test + device/provider: Dell. Tools with pre-started workers 0.01-0.13 s (was ~0.55 s). `python -m iris.owner_setup --check` on the owner's laptop: AI model works; 3 calendars download (322, 520, 61 events); email not set up; calls not set up; About me has 11 facts, People empty; BitLocker needs an admin terminal to check
Privacy/cost/permission impact: workers stay one fresh process per call (never reused), discarded if settings changed, ended when the window closes, off outside the desktop app (IRIS_TOOL_PREWARM=0 disables). The setup script reuses the existing secret prompts and never prints secrets or exception text
Unresolved limitations: council left at ~17-30 s (three rounds of similar length; cutting a round drops the visible peer review); Microsoft 365 sign-in not built
Next action: owner runs `python -m iris.owner_setup`
### 2026-12-22 School sites through a dedicated browser profile (Claude)

Date: 2026-12-22
Capability IDs: CAP-07 (school mail), coursework, phase 2
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Read school sites through a dedicated IRIS browser`)
Status before -> after: school Outlook/Moodle/Student Centre: not available -> built, offline-tested, awaiting the owner's first sign-in
Code paths changed: `iris/school/` (guard, pages, browser, tools, CLI), `iris/terminal.py` (registered only with IRIS_SCHOOL_BROWSER=true), `iris/brain/engine.py` (school tools only on school messages), `iris/desktop/reminder_service.py` (Moodle due dates in the brief), `iris/owner_setup.py`, `tests/test_school.py`, `tests/fixtures/school/`
Automated test command + count: `.venv\Scripts\python.exe -m unittest tests.test_school` -> 13 OK; full suite OK apart from the known phone-server flake
Live/manual test + device/provider: Dell, Edge with a throwaway profile: launch, DevTools connect, Moodle login page classified as sign-in in 2.2 s, window left open, then closed and the DevTools port gone. No owner sign-in yet
Privacy/cost/permission impact: dedicated profile (IRIS_SCHOOL_PROFILE); the owner signs in and approves Authenticator themselves; IRIS never types, clicks or submits, runs only fixed read-only page scripts, opens only allowlisted HTTPS hosts, stops on any other page; browser closed after each read; page text redacted for secrets; nothing saved except a Moodle deadline cache (.local, git-ignored); no send of mail ever
Unresolved limitations: fixtures are synthetic (standard Moodle, Outlook web and PeopleSoft markup); readers must be checked against real pages after the first sign-in; Student Centre URLs are best guesses; reply drafts are written in IRIS for the owner to paste
Next action: owner runs `python -m iris.school setup`, then `python -m iris.school check`
### 2026-12-22 Open installed apps by name (Claude)

Date: 2026-12-22
Capability IDs: computer control (app launching)
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Open installed apps by name, asking once`)
Status before -> after: five fixed apps (Chrome, Obsidian, Notepad, Calculator, File Explorer), each launch asked -> any installed Start-menu app; asks the first time, then opens directly
Code paths changed: `iris/desktop/app_catalog.py` (new), `iris/desktop/action_tools.py` (`desktop_open_installed_app`), `iris/desktop/commands.py` ("open X", "show my apps", "remove X from my apps"), `iris/desktop/app.py` (list loaded at start), `tests/test_app_launch.py`
Automated test command + count: `.venv\Scripts\python.exe -m unittest tests.test_app_launch` -> 8 OK; full suite 1,677 OK
Live/manual test + device/provider: Dell. Real Start list: 167 entries, 121 openable after filtering; "spotify", "word", "chrome", "anki", "cursor", "discord" resolve to one app each; PowerShell, Command Prompt and the Python interpreter are refused. List read 1.0 s cold (now at start-up), match 0.4 ms. No real app was launched while the owner was away
Privacy/cost/permission impact: no model call; launch is `explorer.exe shell:AppsFolder\<AppID>` from Windows' own list (no shell, no arguments); terminals, interpreters, admin tools, uninstallers and script files are never opened; first launch asks the owner (YELLOW approval) and a yes adds it to `apps.json` (owner-editable; hand-added unsafe entries are ignored); lockdown blocks launches; every launch is in the action history
Unresolved limitations: opening a specific file or website with an app is not built yet; launches are reported as requested, not verified visible
Next action: owner tries "open Spotify" in the IRIS window
### 2026-12-22 Security-relevant package updates (Claude)

Date: 2026-12-22
Capability IDs: platform security
PR / commit: branch `phase1/agent-loop` (subject `[Claude] Update security-relevant packages`)
Status before -> after: certifi 2026.10.19 -> 2026.11.20, cryptography 50.0.2 -> 51.0.1, urllib3 2.8.0 -> 2.8.1, idna 3.20 -> 3.22, websockets 17.3 -> 17.4; all pinned in requirements.txt. pip stays 26.2 (its self-update was refused by Windows while IRIS was running from the same environment; IRIS does not use pip at runtime)
Code paths changed: `requirements.txt`, `tests/test_project_backup.py` (cryptography 51 made Fernet a compiled class whose methods cannot be patched on an instance; the encryption-failure test now hands the backup code a failing cipher instead)
Automated test command + count: `.venv\Scripts\python.exe -m unittest discover -s tests -q` -> 1,682 OK; `pip check` clean
Live/manual test + device/provider: Dell; updated packages import; backup encrypt/restore round trips pass
Privacy/cost/permission impact: downloaded from PyPI with the owner's approval in this session; two leftover folders from the failed pip self-update were removed
Unresolved limitations: pip 26.3.1 can be applied later with IRIS closed: `.venv\Scripts\python.exe -m pip install pip==26.3.1`; Python is still 3.13.1; SSLKEYLOGFILE (Avast) unchanged by request
Next action: none
Update 2026-12-22 22:46: the pip self-update was retried with IRIS and its tools server closed (owner's approval) and still failed. Cause: the files in `.venv\Lib\site-packages\pip-26.2.dist-info` carry permissions from the Codex sandbox accounts; the owner's account has write and read but no delete, so pip cannot remove its old files. Not changed without the owner. Fix (an administrator terminal): `icacls ".venv\Lib\site-packages\pip-26.2.dist-info" /grant "%USERNAME%:(OI)(CI)M" /T`, then `.venv\Scripts\python.exe -m pip install pip==26.3.1`. IRIS was restarted; pip 26.2 works and `pip check` is clean.
### 2026-12-24 Multi-step desktop tasks v1 (Claude)

- Capability: CAP-21/CAP-22. Code: `iris/desktop/desktop_task.py`, wired in `iris/desktop/runtime.py` ahead of `DesktopCommands.handle`; Escape in `web/app.js` sends "stop the task" while busy.
- What it does: "open Moodle, then my lab report and set volume to 30" becomes up to 6 steps, split by the host from the owner's words (model output never chooses a step). Every step must be an existing desktop command (open, volume, mute, find). IRIS shows the numbered plan and asks once; each step then runs through `DesktopCommands`, so anything not already approved asks again. "Stop", "cancel" or Escape sets a flag checked before every step. Each step is an action-history receipt (`desktop_task_step`: outcome only, never the words). Stopped steps are recorded as interrupted.
- Tests: `tests/test_desktop_task.py` (8): splitting, shared verbs, chat and mixed requests rejected, nothing runs when declined, order and receipts, stop mid-task, stop from another thread, failed/declined steps reported without native text. Full suite 1753 OK.
- Not tested: live in the window (owner asked to test later). The step already running finishes before stop takes effect. Success is read from each command's reply text.
- Next: model-proposed plans shown for approval; undo for opened windows; UI checklist of steps.

### 2026-12-24 MCP: changes after a free-text read are flagged (Claude)

- Capability: security (R-02 prompt injection). Code: `iris/mcp_server.py` (`FREE_TEXT_TOOLS`, `FREE_TEXT_WINDOW`).
- Every MCP change already needs the owner's explicit yes in the IRIS window. A hard block after any read would also stop legitimate "read my tasks, then complete one". Instead, for 10 minutes after a notes, document or job-ad read (text someone else could have written), the approval starts with "Caution: this change follows a read of your notes or documents; approve only if you asked for it."
- Tests: `tests/test_mcp_server.py` (no flag after IRIS's own task list; flag after a free-text read; flag lapses after 10 minutes).
- Not tested live through Claude Code.

### 2026-12-30 Live test of the real window, and what it found (Claude)

`scripts/test_window.py` (launch entry `iris-test`) runs the real server, page and free model with a throwaway data folder, no Fish credits, and no calendar, mail or school connections. Opening apps is real. Speech was recorded as text, not played; no microphone was used.

Found and fixed:

- "Open calculator and then open Notepad" still asked first. A plan that only opens things now starts at once; private apps and volume changes inside a plan still ask.
- After a spoken yes or no, the result was never spoken and the orb stayed on "thinking".
- Another request made while a yes or no was pending was dropped with only a small on-screen notice. IRIS now says it needs the answer first and listens again.
- A spoken no was refused if it was not tied to the current prompt. A no is now always taken; a yes must still belong to the action on screen.
- Prompts for private sites claimed they would not ask next time (they do). Declining said "This execution was not explicitly approved."; now "Understood, sir. I didn't do that."
- Opening a web address read the Windows app list first (4.7 s, once per start). The prompt for a private site went from 6.7 s to 0.8 s.
- `tests/desktop_app_check.cjs` had been failing unnoticed because nothing ran it. `tests/test_page_checks.py` now runs every page check with the Python suite.

Seen working live: chat (0.7 to 1.5 s once warm), a new question and Space both cut off speech, opening Notepad without a prompt, the private-site prompt with a no, and "What do I have today?".
Not tried live: a spoken yes with a real microphone, "Hey Jarvis", Fish speech, a multi-step plan after the fix, stopping a plan part-way.
First message after a start: the memory-search model loaded on first use. `warm_up()` in `iris/desktop/app.py` now loads it in the background with the app list. First reply, two runs each: 9.9 and 7.3 s without, 2.6 and 3.5 s once loaded; later replies about 0.6 s. Loading takes 6 to 12 s with little free memory, so a message sent straight after opening still waits for it.

### 2026-12-30 Lost localhost replies: cause found and fixed (Claude)

- Symptom: about one timing test per full run failed with a timeout; `test_phone_server` failed about 1 run in 13 even alone. The reply headers arrived, the body never did, and the connection stayed open.
- Cause, proven without IRIS code: with a bare Python standard-library server on this laptop, replies sent as two writes (headers, then body) stalled 37 times in 8,000; the same replies sent as one write stalled 0 times in 8,000. A second run over five body sizes (17 bytes to 60 KB): 178 of 12,500 against 2 of 12,500. So one write removes nearly all of it, not all. Something on the laptop drops the second packet. Avast's web filtering is suspected, not proven, and was not changed.
- Fix: all five local servers (`iris/desktop/server.py`, `iris/ui.py`, `iris/phone/server.py`, `iris/call/service.py`, `iris/claude_code/approvals.py`) buffer the reply and send it in one write. This also removes occasional frozen requests in the real window. Streamed speech still flushes every chunk.
- Second line of defence, after a live page load lost one file: the loader requests a lost script again (three attempts), and read-only polls have a time limit. Before this, one lost reply stopped the approval poll until a reload. Requests that act are never cut off or repeated, so a lost chat reply can still leave one request hanging.
- Client timeouts in 11 test files are now `LOCAL_TIMEOUT = 15`, for a busy laptop. Tests that check timeouts themselves are unchanged.
- Checked: `test_phone_server` 0 failures in 60 runs.

### 2026-12-24 "What do I have today?" through the daily briefing (Claude)

- Code: `iris/brain/engine.py` (`MY_DAY`, `OTHER_DAY`). One-part "what do I have today / what's my day like" questions read the daily briefing (events and what is due) directly instead of the model picking three reads first. The answer is final, so its first sentence can be spoken early. Other days and multi-part questions are unchanged.
- Live (synthetic benchmark data, free model): first sentence 1.26 s, was 3.11 s; full reply 4.1 s.
- Tests: `tests/test_agent_loop.py` (routing patterns). Not heard in the running app.

### 2026-12-24 Opening apps never asks; private ones ask and accept "yes" by voice (Claude)

- Owner's decision in chat: "no point in giving commands to open apps if its gna ask me to approve ... js let iris open it", then "for apps that r like private ... require approval but it can be approved by voice".
- Code: `iris/desktop/action_tools.py` (`LAUNCH_TOOLS`), `iris/desktop/commands.py` (`PRIVATE_WORDS`, `is_private`, `IRIS_PRIVATE_APPS`), `web/app.js` (yes/no answers an on-screen approval; IRIS listens right after asking).
- Opening an app, site, document, folder or the workspace that the owner asked for runs at once (the receipt records the standing approval). Banking, payments, crypto, password managers, authenticators, messaging, mail (Outlook, Gmail) and photos still ask; "yes", "go ahead", "do it" or "no" by voice answers. Volume changes still ask. Model-proposed launches are not covered (origin must be the owner).
- Tests: `tests/test_open_targets.py`, `tests/test_app_launch.py`, `tests/test_m69_readiness.py`. Not tried live.

### 2026-12-24 Wake word "Hey Jarvis" (Claude)

- Owner approved the download in chat ("i approve all 4"). Files: openWakeWord v0.5.1 release (Apache-2.0) `melspectrogram.onnx` (1.09 MB), `embedding_model.onnx` (1.33 MB), `hey_jarvis_v0.1.onnx` (1.27 MB) in `.local/wakeword/` (git-ignored), SHA-256 pinned in `iris/voice/wake_word.py`; files with other contents never load. No pip package: it would have pulled in scipy and scikit-learn; the three models run on the onnxruntime IRIS already has.
- Code: `iris/voice/wake_word.py` (scorer, 44.1 to 16 kHz resampling, own thread, about one second of audio in memory only), `iris/desktop/clap_listener.py` (same microphone stream; a detection counts exactly like a double clap; paused while IRIS is busy or speaking). On when the verified models are present; `IRIS_WAKE_WORD=off` disables. Works while double-clap standby is on.
- Checked: Windows offline voice "Hey Jarvis" scores 0.998; "Hey there, what is the weather like today?" 0.001; "Iris, open Moodle please" 0.000.
- Tests: `tests/test_wake_word.py` (hand-off, paused while busy, close, verified-files switch, real models on synthetic speech). Not yet tried with the owner's voice and microphone; false wakes per hour not yet measured.

## M7.1 stabilisation (31 December 2026)

Lifecycle records, one rule for text other people wrote, fuller backups, free-only spending and live capability answers.
Evidence, limits and what is still unproven: [M71-STABILISATION.md](M71-STABILISATION.md).

## M7.2 daily use (1 January 2027)

Ordinary requests run end to end: Calculator, Notepad, Explorer, memory and list changes, notes, the daily briefing, recovery after a restart.
Evidence, limits and what is still unproven: [M72-DAILY-USE.md](M72-DAILY-USE.md). Voice steps for the owner: [VOICE-CHECKLIST.md](VOICE-CHECKLIST.md).
