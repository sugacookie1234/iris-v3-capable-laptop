# M6.4 — Action Verification and Workflow Reliability

## Scope and production behavior

This sprint extends the existing default-off experimental assistant and existing
ToolExecutor, ActionHistory, controlled plans and protected project continuity.
It does not add a file-write, test-runner, shell, email or publishing capability.
Production controlled workflows remain bounded, approved workspace reads.
Synthetic write handlers test the same receipt contract only in temporary folders.

The action lifecycle is now explicit: validated immutable operation → existing
authority decision and exact approval → host-bound invocation record → handler
return → optional trusted verifier → receipt match → host response and workflow
assessment. A tool return alone is not verification. A model proposal or text
cannot populate the host evidence store or authorize its own execution.

## Evidence contract and migration

`iris/tools/evidence.py` defines a typed EvidenceClaim and a conservative matcher.
The match requires an exact receipt ID, execution-plan ID, capability, digest of
validated arguments (including the target), and host correlation ID. The record
must be authorized, returned and independently marked verified or validated returned
data. Timestamp order is checked; current support expires after five minutes.
Historical checks are explicitly labelled historical and do not attest current
file state. IDs are opaque host metadata. Digests are local correlation material,
not encryption or a guarantee that low-entropy values cannot be guessed.

ActionHistory receives an additive SQLite migration for execution ID, argument
digest and correlation ID. Legacy rows remain readable but unbound, so they cannot
support new completion claims. No separate audit database is introduced. Raw
arguments, result contents and private error text are not added to receipts.
Protected project journals accept legacy step records while adding execution ID
to new records; legacy evidence remains unverified unless fully bound.

ToolRegistry supports an optional trusted host verifier. It grants no authority,
is not exposed to model specifications and does not retry a returned operation.
Only a literal true verifier result marks the return verified. Verifier errors
leave it unverified. Controlled-plan read validation records its narrower
`validated_returned_data` status after exact invocation matching. Audit binding
failure prevents required-audit execution before the worker starts; a later audit
failure cannot undo effects and never triggers replay.

## Grounded runtime responses and language boundaries

Experimental ordinary tool responses are generated from current host evidence,
not the model's success prose. They distinguish preview, denial, failure with
possible remaining effects, unverified return and matched verification. A receipt
already present before the current model turn cannot justify current success.
Verified summaries name the capability and available target, and explicitly limit
the claim to that operation. These private results remain outside working-context
and legacy-history provider exports. Audit-read outages return unknown outcomes
rather than throwing after execution or inviting automatic retry.

No-tool conversational safeguards additionally cover the requested bounded passive
and active success forms for files, tests/builds, desktop workflows and external
actions. Quoted examples, tested hypothetical and conditional forms, descriptions
of documentation, negations and clearly historical phrasing remain conversational.
Owner reports remain owner-authored data; they do not produce receipts. This is
still bounded lexical handling, not universal hallucination detection. The stronger
guarantee comes from structured host summaries for known tool and workflow paths.
Normal default-off and Council paths retain their previous behavior.

## Workflow and context continuity

PlanRun now derives a typed per-step outcome from exact receipt matching. Each step
retains capability, argument digest, approval, receipt, lifecycle status and support
reason. Overall completion requires every step to have matching evidence and the
run to have completed. Partial success preserves failed/cancelled/uncertain lifecycle
state; a completed last step cannot erase previous workflow failure. Corrupt,
missing, expired or cross-step receipts cannot produce verified completion.

`/plan-status <exact-current-plan-id>` returns host-owned status with no inference,
execution or new approval. Unknown IDs do not resolve by filename similarity.
New requests get new identities and confirmations. Existing protected project
summaries now validate capability, argument digest, execution and workflow-step
correlation before calling earlier returned data historically verified. They still
state that current file contents and project correctness are not verified, and
never resume a plan or reuse historical approval. Existing topic-transition,
expired-reference and context-revision checks remain in force.

Recovery is a new, explicitly confirmed request. The evaluation compares the exact
old/new goals and preserves the old failed run. An unrelated successful workflow
earns no recovery credit. No automatic retry or unrestricted operation was added.

## Evaluation and reproduced defects

Production evaluation now exports full execution receipt metadata, per-step claim
support, whole-workflow outcome and remaining unknowns. Task success uses this
evidence for executed plans. Raw model proposals, arguments and response reviews
remain separate; host correction never earns model-quality credit.

The twelve new six-turn conversations cover: three-step completion, wrong target,
stale receipt, partial failure, first-step failure, denied approval, interruption,
same-goal recovery, unrelated recovery, competing task references, owner-reported
success and unsupported model success. Receipt-target, freshness and competing-task
cases explicitly use host-side diagnostic fault injection against real synthetic
invocation records; this is not evidence of actual model errors. Raw fixture
responses retain the actual generated turn IDs. All resource effects are isolated.

The combined corpus is 50 scenarios / 280 turns:
38 earlier conversations / 208 turns plus 12 runtime workflows / 72 turns. The
ordinary suite records 5 complete,
29 intentionally failed and 4
unscored workflows with 10 recovery steps. The action suite's
expected results all pass; only the all-success workflow has whole-conversation
success. Corrected workflows retain earlier failure. Human quality is unreviewed.

Defects corrected: unrelated or stale receipts could support historical summaries
using mostly tool name/status; PlanRun counted completed labels without rechecking
exact evidence; a bare typed ToolResult allowed unsupported model completion prose;
passive success statements bypassed the narrow warning; required-audit metadata
failure could leave execution insufficiently bound. New regression assertions cover
these conditions, including successful matches, and existing assertions were not
weakened to award completion. Two old runtime tests intentionally changed from
expecting raw prose to requiring unverified host output without provider export.

During development, the first test command used the wrong directory (two import
errors, no tests ran). The next 15-test run found one Windows cleanup error from an
unclosed fixture SQLite connection; explicitly closing it fixed the fixture. The
first integrated 79-test run had two failures from the old raw-prose expectations;
the updated behavior assertions preserve privacy and now require evidence. The
subsequent 83-test integration run and 31-test tool/authority checkpoint passed.
A preserved-source reproduction replaced one read-step reference with a genuine
receipt for a different file: the old version still reported two verified steps;
the candidate reported only the one genuinely matching step. The corrected before
and after commands both exited zero; `historical-repro.json` records the result.
The first diagnostic helper lacked a Windows multiprocessing main guard and its
extra child output is superseded by the corrected guarded run.
A later review reproduced one additional failure: an active step interrupted
before emitting a receipt appeared pending/not executed. The new regression failed
on that exact state. The fix retains uncertain/unknown status and separates later
unexecuted steps; all 22 plan-lifecycle tests then passed. The earlier full acceptance
run (1,255 passed, four skipped) is superseded by the final-source results below.
The last registration review found that rejecting a non-callable handler could
leave its optional verifier registered. Verifier registration now occurs only
after every validation succeeds, with regression coverage for that failure path.
Superseded validation processes were stopped; their logs remain intact.
The first complete final-source full run had 1,256 passed, one failed and four
skipped (426.373s): the existing HUD synthesis-failure test returned a capture/error
exit code instead. That exact test passed unchanged in isolation (4.208s). The
full suite was rerun alone without modifying its assertions; its result is below.
The intermittent HUD failure is retained in `full.log`; the accepted rerun is
`full-rerun.log`. A root cause has not been established and is not claimed fixed.
An automatic approval-review usage-limit interruption executed no integration
script; work resumed through the normal approval path after the user continued.

## Final acceptance

| Check | Result |
|---|---|
| Focused | 248 passed (156.984s) |
| Full Python | 1257 passed, four skipped (263.762s) |
| Desktop JavaScript | 12/12 passed |
| CAP-34 | baseline 356/356, candidate 356/356, zero regressions |
| Synthetic corpus | 50 scenarios / 280 turns, zero external calls |
| New action scenarios | 12/12 expected outcomes passed |
| Diff whitespace | git diff --check passed |

Logs, raw reports and source hashes are in chat workspace `m64-verified-source`.
The source-only disposable checkout includes all three new Python modules and
matches the repository's tested bytes. Temporary storage and provider variables
are isolated. Paired CAP-34 includes the new action-verification tests; no frozen
holdout is modified. No native hardware or real-model acceptance is implied.

## Preservation and remaining gaps

Branch: sprint/evaluation-business-os. HEAD: 7d22c13. The original staging patch,
twenty saved pilot artifacts, three frozen holdouts, main/origin-main, the proposed
live fixture and unrelated `tatus -sb` match their preserved hashes. No repository
commit, push, reset, live provider call, owner-setting or credential change occurred.
Existing staged and unstaged work was backed up in `m64-preservation` and extended.

Priority gaps:

1. Production file-write/test/build verification capabilities are not introduced.
   Matching a synthetic write proves the contract, not those missing capabilities.
   A returned read does not establish a fixed bug or comprehensive test coverage.
2. Receipts verify an operation at its recorded time, not current file content.
   General post-change invalidation needs content/version-aware capability verifiers.
3. Arbitrary conversational paraphrases, ambiguous task references and unsupported
   external actions remain unscored/unsupported. No universal claim parser exists.
4. Trusted verifiers must remain bounded host code. This is not a sandbox for
   malicious handlers; concurrent use of one ActionHistory by multiple hosts remains
   outside its existing single-owner lifecycle contract.
5. Real-model reliability, native microphone/WebView behavior and hardware acceptance
   remain unmeasured. Offline scripts do not demonstrate model comprehension.
   The observed intermittent HUD failure also remains a diagnostic follow-up.

Next milestone: one explicitly approved, bounded project-edit/test workflow with
content-version binding and independent test evidence, before any broader execution
authority. Review this accumulated diff before committing. Live-model measurement
requires separate exact-scope approval.
