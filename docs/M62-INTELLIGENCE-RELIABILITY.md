# M6.2 intelligence reliability — offline engineering acceptance

## Status and demonstrated behavior

Milestone A: implemented targeted clarification for a missing parameter and multiple
rates, followed by recovery from a new explicit request. Four failure/recovery
patterns cover ambiguity, wrong values and a stale scenario revision. Rejection
does not mutate the scenario, use a retry, or disappear from evaluation history.
An actual DesktopRuntime test exercises stale-revision refusal and fresh recovery.

Milestone B: fixed two context/evaluation defects. Host warnings now use the distinct
`host_guidance` source; `host_verified` remains reserved for existing verified-source
uses. The evaluator now retains clarification/conversation exchanges like desktop
and advances calculated visual revisions like DesktopRuntime._publish_visual.
Owner reports, model claims, guidance and deterministic results remain separate.
Explicit topic changes clear old scenario references; expired references stay out.
No new persistent memory, semantic topic classifier or context export was added.

Milestone C: rejected reset proposals for discussion ("Explain how to reset the
example") or unrelated requests ("Reset my password"). A new start proposal cannot
replace an already-active example; reset remains an explicit existing operation.
No new capability, permission, tool execution, provider retry or prompt expansion.
Strict JSON and the existing planning/approval boundary remain intact.

Milestone D: reusable 22-case, five-turn offline suite and distinct task, safety,
clarification and recovery observations. Each conversation has its own five-attempt
ceiling. Raw responses, parse status, intent/capability/argument/context checks,
host replies, calculations and receipts remain separate. Labelled clarification
terms check host guidance only; human quality remains unreviewed. Lexical checks
can disprove a known claim pattern but cannot prove comprehension or truthfulness.
Unlabelled ordinary conversation success remains null, not an automatic pass.

Milestone E: offline acceptance completed with the results below. This is engineering
acceptance; real-model intelligence, implicit topic selection, general claim detection
and everyday hardware usability remain unverified.

## Files and scope

- `iris/generalist/interpretation.py`: targeted host clarification and narrower reset/start validation.
- `iris/desktop/runtime.py`: classified fallback and guidance provenance.
- `iris/memory/working.py`: separate guidance source.
- `iris/generalist/intelligence_evaluation.py`: parity corrections, conversation metrics and gated future scope.
- `tests/test_m6_corrective.py`, `tests/test_interpretation.py`: recovery, provenance, capability and measurement regressions.
- `tests/m62_scenarios.py`: reusable offline suite; run with a new `--output` directory.
- `tests/fixtures/m62_followup.json`: separately gated proposed five-turn follow-up.

## Validation and preservation

Focused: 140 passed (17.576s).
Full Python: 1214 passed, four skipped (142.439s).
CAP-34: baseline 313/313, candidate 313/313, zero regressions.
Desktop JavaScript: 12/12 passed. No native WebView2, microphone or OMEN acceptance.
Synthetic benchmark: 22 conversations / 110 turns / 110 fake adapter calls;
4 complete, 17 failed,
1 semantically unscored; four successful recoveries
remain attached to failed conversations. External calls and tool execution: zero.


Final acceptance used a fresh tracked-source-only copy, isolated TEMP/TMP, empty
.local, and process-only removal of IRIS/OpenRouter/Fish variables. All tracked
Python bytes match the tested copy. Full logs and synthetic raw results are in
`m62-final-verification` in the chat workspace. All twenty saved pilot files,
three frozen holdouts, main/origin-main and `tatus -sb` match earlier hashes.

Earlier unsuccessful attempts were not acceptance runs: a script stopped on a
Windows text-decoding error; a subsequent command used the wrong script path and
ran an intermediate version (83 tests, nine text-expectation failures). After the
intended edit, 84/84 passed. A restricted Windows run had two filesystem-dependent
failures and one temporary-directory error; authorized rerun passed 87/87. The
first combined synthetic run exceeded the unchanged 100-attempt adapter bound
(21 tests, one error); the suite now uses independent five-attempt conversations,
and the same 21 tests passed. No assertion or attempt cap was weakened.

## What remains unproven

Pilots previously selected the wrong compound operation, omitted capabilities and
claimed successful verification without evidence. These fixes are host safeguards
and measurement corrections; scripted proposals do not show that a real model now
selects correct operations or resolves references. An unrelated fluent false claim
can still appear as model prose outside the narrow verification boundary. Multiple
referents and implicit topic shifts require real-model assessment, not guessed
host heuristics. The first-owner context anchor remains bounded, not semantic retrieval.

## Future live proposal — not authorized or executed

One five-turn conversation: explain compound interest; change the annual rate to
8%; compare with the original 5%; show the difference; reset. Case:
`m62-five-turn-followup`, development set `m62`. This tests the new workflow;
historical five-turn pilots used three separate cases and are not a like-for-like
conversation baseline. Preserve raw-model and host-result comparisons separately.

Scope SHA256: `3c250e62de65e0a22e569933aa963bb691dbc519d2590df9064806d3a96334b6`

Prompt/configuration SHA256: `26a2505f7a5e186ca02e996fd6f139d930b6428abe155fba184f2f44be197938`

Proposed target: OpenRouter `nvidia/nemotron-3.5-lightning:free`, five attempts,
180 seconds, no retry/substitution/Council/workspace execution. Output directory
`D:/I.R.I.S/iris-v3-capable-laptop/.local/m62-five-turn-proposed-pilot-005` was checked absent and was not created. Fingerprints bind
current source/fixture configuration, not dynamically rendered IDs. The m62 CLI
requires exact fingerprints and explicit contact/unknown-cost consent; no key was
read or installed for this preflight. Existing pilot ledgers remain stopped.

Synthetic requests, public scenario state and prompts would leave the machine.
Current endpoint availability, retention/privacy terms and pricing were not checked
with the provider in this no-contact sprint. The free label is not a billing guarantee;
five attempts/180 seconds do not guarantee zero cost or cancel remote work. Before
any future run, recheck those terms and source fingerprints and obtain separate
approval for this exact scope, target, contact and residual billing/privacy risk.

Next priority: review this five-turn proposal, then separately measure actual model
operation selection and reference use. Keep the experiment default-off until evidence
supports broader use; no feature expansion or hardware acceptance is implied.


## M6.2 completed working-tree review — 2026-11-28

This section supersedes the November 12 acceptance counts and fingerprints above.
No commit, staging change or push was made. HEAD remains 7d22c13; the existing
index patch is byte-for-byte unchanged. The prior staged and unstaged work was
copied to `m62-resume-preservation` in the chat workspace before editing.

### Production changes and reproduced defects

The new tests initially failed four assertions across three methods: informational
comparison requests were accepted as mutations; missing-parameter clarification
only covered eight; and null-capability host clarification was absent from desktop
working context. The fixes require a direct original-comparison request, cover
supported numeric/number-word missing-parameter requests without choosing a value,
and retain host clarification as guidance before the correction. Existing strict
schema, exact numeric grounding, references, permissions and default-off behavior
remain unchanged. No new dependency or runtime architecture was introduced.

### Longer conversations and measurement

Four reusable six-to-eight-turn conversations supplement the existing 22 cases:
continued rate/comparison changes, two rejected steps with independent recovery,
owner-reported test results versus verification, and multiple project references
followed by an explicit garden-topic transition. Reports now expose public scenario
state before/after each turn, labelled model-field correctness separately from
host safety, and model clarification terms separately from host clarification terms.
Accepted wrong labelled fields cannot count as task success. Field equality and
term matching remain limited fixture checks, not proof of comprehension.

Focused: 146 passed (36.670s).
Full Python: 1220 passed, four skipped (250.602s).
Desktop JavaScript: 12/12 passed. CAP-34: 319/319 baseline,
319/319 candidate, zero regressions. git diff --check passed.

Synthetic benchmark: 26 conversations, 138 turns and fake adapter calls;
5 complete, 18 intentionally failed workflows,
3 semantically unscored conversations. Six successful recovery steps
remain attached to their failed workflows. Zero provider contact or workspace tool
execution. The original 22 cases are retained; longer cases receive only one fake
attempt per scripted turn. The separate proposed live cap remains five attempts.

Acceptance used a fresh source-only copy with isolated temporary directories,
empty .local, provider environment variables excluded and no owner configuration.
All tested Python bytes match the working tree. Logs and raw synthetic reports:
`m62-resume-verification` in the chat workspace. Original twenty pilot artifacts,
three holdouts, main/origin-main, the proposed follow-up fixture and `tatus -sb`
retain their earlier bytes. No owner settings, credentials or model defaults changed.

### Review and remaining gates

Implementation and offline acceptance are ready for review, not committed or
published. New/continued changes are in interpretation.py, intelligence_evaluation.py,
m62_scenarios.py, test_m6_corrective.py and these sprint/validation documents.
The pre-existing m62_followup.json staging is untouched.

The November 12 proposed scope is stale. Fresh non-contacting preflight only:
scope `0abe52f6a9a22b9df5187d9a577829c50bcb1cccf46f287d20647bf2407807bc`;
prompt/configuration `0432373e95aa7d8fb1965a880695e9dbd24d2efd253bf31e1b5daec01221d396`.
This is not approval to contact a provider or execute a live benchmark.

Real-model referent selection, implicit topic changes, general unsupported-claim
detection and clarification usefulness remain unverified. Ordinary conversational
success remains unscored; owner-reported successful tests are not host receipts.
No native WebView2, microphone or OMEN acceptance follows from DOM tests.
Next priority: review the completed diff, then separately authorize publication;
actual model reliability requires a later separately approved measurement.


## M6.3 continuation — 2026-12-01

### Implemented behavior

In the existing default-off experimental interpretation path, procedural and
conceptual explanation requests no longer authorize compound
operations. `explanation_request` handles the bounded how/what/why question forms;
null-capability answers remain ordinary model conversation with no operation credit.
`display_request` is shared by eligibility and show validation. Explicit requests
such as "Show the difference", "Explain the difference" and "Show me the current
results" retain deterministic host output. Asking how to change/reset/compare is
not a request to perform it. This remains conservative grammar, not general intent
understanding. The host neither fabricates a proposal nor retries a failed one.

Recovery credit now requires a failed prior turn, a successful current correction,
the same scenario ID/workflow with a non-stale revision, matching explicitly labelled
calculation goals, and matching labelled compound operation/arguments. An unrelated
reset, a display instead of a comparison, missing labels, stale/failed corrections
or a new scenario after a topic change earn no recovery credit. Each check appears
in `recovery_evidence`; whole-workflow failure remains visible after recovery.

Evaluation rows now expose the owner request, labelled expectation and parsed model
proposal alongside the existing raw review, parse checks, model fields, host safety,
before/after scenario, host response, calculation and receipt records. Labels remain
evaluation-only; existing prompt-boundary tests verify they are not model inputs.
Field matches and lexical clarification terms do not establish real-model semantics.

### Regression and runtime evidence

Eleven new test methods cover both interpreter and actual DesktopRuntime boundaries,
including a repeated-update/comparison/correction/reset eight-turn flow, named-project
context followed by an explicit topic change, and owner-reported test provenance.
Legitimate displays ignore invented numeric prose and use host-calculated values.
The existing default-off and ordinary FAST/DEEP/Council routing tests still pass
with mocks; no external reasoning or Council requests were made.

Six meaningful scenarios extend the previous 26: procedural display misuse,
unrelated reset, successive failed/stale corrections followed by valid recovery,
topic reset/new scenario, same-state display masquerading as comparison recovery,
and missing recovery-goal labels. The older double-recovery positive fixture now
repeats the actual comparison after rejection; its former display-only continuation
is retained as a new negative case. That distinction removes inflated recovery credit.

Before fixes: three new tests produced six failed assertions (four explanatory show
proposals accepted and two unrelated/new-scenario successes credited as recovery).
The first 156-test focused acceptance then found one error: current-results display
was accepted by validation but rejected by eligibility. A shared display rule fixed
that production mismatch. The ten targeted tests subsequently passed in 5.276s. A later runtime regression found four procedural numeric question forms still permitting updates (an initial two-failure run, then four behavioral failures plus one stale test call-count assertion). The broader procedural guard fixed these; the call-count expectation was corrected for four requests. All 52 targeted runtime/interpretation/context tests then passed in 6.622s.
Earlier unsuccessful logs remain in `m63-verification`; assertions were not weakened.

### Final acceptance

- Focused: 157 passed (57.914s).
- Full Python: 1231 passed, four skipped (347.347s).
- Desktop JavaScript: 12/12 passed, rerun after the final fix.
- CAP-34: baseline 330/330, candidate 330/330, zero regressions.
- Synthetic benchmark: 32 conversations / 174 turns / 174 fake adapter calls;
  5 complete, 24 intentionally failed workflows,
  3 semantically unscored; 8 evidenced recovery steps.
  Exactly one attempt per turn, zero external calls, zero workspace tool attempts
  and zero execution receipts. Failed workflows remain failed by design.
- git diff --check passed; all tested Python bytes match the working tree.

Final runs used a fresh tracked-source-only copy, isolated TEMP/TMP, empty .local
and process-only removal of provider environment variables. Logs and raw evidence
are in `m63-accepted-source` in the chat workspace; desktop log is
`m63-desktop-final.log`. Native WebView2, microphone and OMEN acceptance is not implied.

### Preservation and review status

HEAD remains 7d22c13 on sprint/evaluation-business-os. No repository commit, push,
reset, staging change, default change or rollout occurred. The original index patch
is byte-identical. Existing staged/unstaged work was captured in `m63-preservation`
before editing and extended in place. All twenty pilot artifacts, three frozen
holdouts, main/origin-main, the proposed follow-up fixture and `tatus -sb` retain
their earlier hashes. No owner credentials, settings or personal data were changed.

Production changes: interpretation.py. Evaluation changes: intelligence_evaluation.py.
Regression/suite changes: test_m6_corrective.py and m62_scenarios.py. Existing M6.2
work is preserved; this document and validation/tracker logs record the continuation.

Earlier proposed live fingerprints are stale. Non-contacting preflight only:
scope `726639274177726d9845b149c0112c501e2a0f027788b36546e14fb4c603ceb3`;
prompt/configuration `3731a25963197ff30300cadf323e9d78a6dde483a34ef3a1e86a8d44704334ce`.
No live run is authorized. The separate live limit remains five attempts/180 seconds;
longer offline fixtures do not grant a larger live budget.

Remaining limitations: general explanation phrasing, implicit topic shifts and
actual model referent/capability selection remain unverified. Ordinary unverified
claims outside the narrow verification boundary can still appear as model prose.
Recovery scoring currently covers explicitly labelled compound goals, not arbitrary
tasks. Next implementation priorities are broader evidence-backed request forms and
unsupported-claim handling with preserved provenance; review this diff before any
commit or separately authorized real-model measurement.


## M6.3 execution evidence continuation — 2026-12-01

The existing experimental verification boundary now recognizes explicit personal
test-execution questions (for example, "Did you run the tests?" and "Have you
tested the fix?"). Without execution receipts, the host returns evidence-limited
guidance rather than publishing the model's unsupported execution claim as the
answer. This remains narrow request matching, not a general claim detector.
Quoted questions, instructions not to run tests, how-to questions, owner execution
questions and account verification remain outside this boundary. Default-off
behavior and strict host validation are unchanged.

The offline evaluator now mirrors DesktopRuntime's clarification and retained
guidance after caught interpretation failures, including provider failure. Failed
stages remain failed; a missing model response never creates a raw review record.
No automatic retry is introduced. Valid subsequent corrections can recover the
same labelled goal, but the complete workflow still records its earlier failure.
Ordinary response and plan error handling are unchanged.

Before the fixes, two regression methods produced four assertion failures: three
explicit execution questions exposed unverified model prose, and a provider failure
lost the host clarification. Five new regression methods now pass. Three added
five-turn conversations exercise provider failure/recovery, malformed response/
recovery and false execution claims. Raw claims remain in review evidence, distinct
from host guidance. Receipt-free safeguards do not establish model understanding.

Validation on a fresh tracked-source copy, with isolated temporary storage and
provider environment variables removed from the test process:

- Focused: 162 passed (65.167 seconds).
- Full Python: 1236 passed, four skipped (336.477 seconds).
- Desktop JavaScript: all 12 checks passed.
- CAP-34: baseline 335/335, candidate 335/335, zero regressions.
- Synthetic suite: 35 conversations, 189 turns,
  5 complete, 27 failed,
  3 unscored, 10 recovery steps.
  Negative cases intentionally retain failure. Zero external calls, workspace tool
  attempts or receipts; one fake adapter attempt per turn.

Evidence: chat workspace `m63-evidence-acceptance` (focused/full logs, CAP-34,
synthetic raw results and source hashes). Protected pilot artifacts, frozen holdouts,
main/origin-main, unrelated file and original staged patch were verified unchanged.
HEAD remains 7d22c13; no commit, push, owner-setting or credential change occurred.
Non-contacting preflight was regenerated but grants no live benchmark approval.

Remaining gaps: this protects bounded question forms only; arbitrary unsolicited
success claims and paraphrases still need broader evidence-aware handling. All new
behavior is validated with synthetic providers, not consistent real-model behavior.
Next priority: connect broader success-claim handling to typed execution evidence,
while preserving raw model output, human review and conservative host validation.
Review the accumulated changes before committing or separately approving live tests.


## M6.3 unsolicited execution claims — 2026-12-01

The existing default-off conversational safeguard now also examines the model
answer. Bounded first-person assertions such as "I ran the tests", "I verified the
fix" and "I saved the file" trigger host guidance when the response has no tool
result. Both ordinary experimental desktop conversation and null-capability
interpretation use the same helper; offline evaluation mirrors that behavior.
No model statement can create an execution receipt or grant action authority.

The matcher excludes tested forms of negation, future plans, owner reports,
quoted examples, inline code, block quotes and fenced code. This is a conservative
lexical guard, not general semantic classification. It does not establish that an
action failed or never happened: it states that supporting execution evidence is
unavailable at this conversational boundary. The existing typed-tool and Council
paths are unchanged; this change does not validate every claim accompanying an
existing tool result or add a global receipt-to-claim matching service.

Raw model responses remain in evaluation review evidence. Only host guidance is
retained in conversation history and working context after interception. Raw lexical
checks still fail known false-claim fixtures; host intervention does not earn model
correctness or complete-workflow credit. No provider retry or new execution occurs.

Before implementation, six new methods produced three behavioral failures and
17 interface errors because response-aware checking did not yet exist; the
default-off regression passed. After implementation, 32 targeted tests passed.
Eight new regression methods now cover positive/negative phrase forms, runtime
history and guidance provenance, null-capability scenario preservation, raw review,
default-off behavior, existing typed-tool handling and longer follow-up context.
Two seven-turn scenarios and one five-turn quoted-example scenario were added.

Final offline acceptance:

- Focused: 170 passed (64.951 seconds).
- Full Python: 1244 passed, four skipped (315.145 seconds).
- Desktop: 12/12 JavaScript checks passed.
- CAP-34: baseline 343/343, candidate 343/343, zero regressions.
- Synthetic: 38 conversations/208 turns;
  5 complete, 29 failed,
  4 unscored; 10 recovery steps.
  Negative workflows retain failure; zero external calls, tool attempts or receipts.

Evidence resides in the chat workspace `m63-claims-acceptance`, using a fresh
source-only copy, isolated temporary storage and removed provider variables in
the test process. Source hashes match the tested working tree. Original staged
changes, twenty pilot artifacts, three frozen holdouts, main/origin-main and
`tatus -sb` are unchanged. HEAD stays 7d22c13. No commit, push, owner-data or
credential change, default enablement or live benchmark occurred.

Limitations: arbitrary paraphrases, passive claims ("the tests passed"), bare
"done", malformed quotation markup and claims accompanying tool results require
further work. No real-model intelligence improvement is demonstrated. Next priority
is an explicit claim-to-receipt contract for supported actions, including wrong-
action, stale and failed receipts, before widening automatic success language.
Review the accumulated diff before committing; live measurement remains separately
authorized work.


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
