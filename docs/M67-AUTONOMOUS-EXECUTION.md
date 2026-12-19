# M6.7 Autonomous Execution Foundations

## Working execution path

The existing Projects panel and `/assist` now perform a complete explicit development task: approved inspection, sourced finding, exact patch, fixed-test preview, exact execution approval, real disposable-file creation/edit, independently repeated verification, and a protected historical result checkpoint. Original projects remain read-only. This first production boundary supports one inspected text file up to 8,000 characters; it does not run arbitrary project scripts or edit the original repository.

Example: inspect `sample.json` containing `{"answer":0}`. Propose `{"path":"sample.json","base_sha256":"<hash from inspection>","replacement":"{\"answer\":42}"}` using `/assist patch`. Prepare `/assist prepare-execution {"name":"json-equals","expected":{"answer":42}}`. Review the exact diff and expected result, then submit the returned `/assist execute <id> <digest>`. The host approval includes the complete source, replacement, fixed check and checkpoint side effects. A new disposable output folder receives the approved edit; the source remains unchanged. The result includes output path, SHA-256, receipt and historical checkpoint ID. `/assist execution-status` reports the current state.

The same flow is exposed in Projects with patch, fixed-check and execution fields. UI outputs distinguish proposed, awaiting approval, executing, verified, failed and cancelled. The status control is available after the outstanding command finishes; cancellation remains independent. A bad test produces FAILED even when the edit was successfully applied.

## Permission and filesystem boundary

Only the registered `project_copy_edit_check` ToolExecutor handler can execute this workflow. An exact immutable proposal binds source root, path, file identity, raw byte hash, replacement, selected fixed test, patch identity and operation identity. The worker repeats the source snapshot after approval. Source reads reject redirected paths, traversal, credentials, hardlinks, incomplete/oversized text and changed observations.

The Windows writer locks ancestor directories against deletion/redirection and creates a new operation directory exclusively inside the runtime's disposable-projects directory. It creates and modifies only its new copy. A consumed proposal cannot run twice; a preexisting operation directory fails instead of overwriting partial output. Partial outputs are retained for review. No cleanup, overwrite of user files, automatic rollback or non-idempotent retry occurs. POSIX execution fails closed until a descriptor-relative writer is reviewed.

Fixed offline check registry: `json-equals` parses and compares exact JSON values with type distinctions; `python-syntax` parses Python syntax without importing or executing it. These checks run in the bounded ToolExecutor child, with a 15-second operation limit, and are independently repeated by the host. There is no shell, project command discovery, package installation, network operation or privilege escalation. Syntax success is not behavioral test success. General pytest/npm/project-specific execution remains unavailable pending stronger process/network isolation.

## Evidence, interruption and memory

The existing DesktopRuntime, ToolExecutor, ActionHistory, WorkingContext and protected ProjectContinuity store are reused. No new global orchestrator or Council replacement is introduced. Before execution, approved work gets a private pending/uncertain checkpoint. After a verified receipt, a separate historical result checkpoint records state, test, hash and receipt without source contents. Pending checkpoints deliberately remain uncertain if a crash or cancellation interrupts work. No path selection or approval is restored on restart. A result-checkpoint storage failure cannot cause the operation to be retried.

The request is explicit user command data; patch content is a proposal; host approval binds the exact tool plan; the returned observation and host verification establish only the stated effects. The existing model router remains unchanged and receives no project content through this path. Real-model generation of fixes, natural-language end-to-end planning and general autonomous coding have not been evaluated or enabled. The foundation is a usable supervised workflow, not evidence of model reasoning quality.

## UFO Windows boundary

M6.6's pinned Microsoft UFO component remains in use. A versioned typed EditorProposal now binds a single application (`iris.disposable-editor`), a fresh simulated window identity, exact text and the fixed open/replace_text/read_back sequence. The adapter verifies the returned observation against exact target, text hashes and strict no-desktop flags, recording structured simulated step outcomes and partial failure/cancellation. The existing host approval and ActionHistory receipt enclose this workflow.

No actual Notepad, browser, personal application or file operation is available through UFO. LiveWindowsAdapter fails closed. Simulated observations never claim real Windows observation. Backend deadlines are cooperative between steps; the actual pinned component has its existing eight-second subprocess timeout, enclosed by the host ToolExecutor's 15-second kill boundary. An arbitrary untrusted backend is not admitted by runtime registration. A future live implementation still needs isolated process/window identity, narrowly scoped input broker, OS isolation and independent visual readback.

## Model Lab

`python -m iris.generalist.model_lab tests/fixtures/model_lab_synthetic.jsonl` validates an explicitly supplied reviewed dataset without training or provider calls. Versioned request/result contracts, an optional offline fixture route, disabled Qwen research registry entries, provenance/schema validation, duplicate and cross-split leakage rejection, and separate exact-match evaluation are implemented. Duplicates are rejected for explicit review rather than silently dropping conflicting examples. Train, validation and untouched test splits are distinct; evaluating test data requires explicit API opt-in. No private conversations, saved memory, protected data or frozen holdouts were imported.

Mock evaluation reports simulated results and no host safety score. Real reasoning quality remains unestablished. Production routing, provider credentials and model defaults remain unchanged. See M7-MODEL-LAB-ROADMAP.md.

## Preservation investigation

Current work, original empty staging and protected-file hashes were snapshotted before implementation. The three previously changed databases have identical clustered modification timestamps on December 5 around 00:53:43 UTC (action history, reminders, jobs). The previous full/CAP logs ended around 00:46–00:48; timestamps alone do not establish a causal link. DesktopRuntime initializes these stores, so ordinary startup is one plausible explanation, not a finding of attribution. No process audit trail tied to those writes was available. Their contents were not opened, copied into fixtures, restored, migrated or cleaned up. Attribution remains unresolved. All final regression runs use a source-only copy with no owner database contents.

## GitHub

The owner's explicit update instruction authorized publishing M6.5 `9c308b4`. Hosted run 47962680513 parsed the repaired YAML and installed dependencies successfully, then failed one of 1,293 Python tests because the ignored `.local` fixture parent was absent. The two-line fixture initialization was validated in a fresh source copy and separately approved for commit/push. New M6.6/M6.7 development remains uncommitted; main is unchanged. Final hosted status is recorded in VALIDATION.md.

## Acceptance and remaining work

See VALIDATION.md for final Python, desktop, CAP-34 and preservation results. Physical OMEN launch, microphone, double-clap, playback and native desktop acceptance were deliberately postponed. No real application automation, model weights, paid provider inference or GPU training was performed.

Remaining: multi-file transactional changes, approved in-place writes, isolated execution of project test suites, stronger durable operation journaling, real-model planning evaluation, and live Windows broker acceptance. The delivered task is one-file disposable edit plus fixed offline checks with truthful evidence and checkpoint recall.
