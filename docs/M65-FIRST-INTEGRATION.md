# M6.5 â€” First real integration and Project Assistant

Base: `07539b4` on `sprint/evaluation-business-os`. Offline implementation, December 2, 2026. Initial December 2 implementation was uncommitted. The owner subsequently authorized an M6.5 commit after local acceptance; push and merge remain unauthorized.

## What is implemented

Project Assistant is an explicit local workflow in `DesktopRuntime`, with a Projects panel in the existing desktop interface. It does not replace the brain, FAST/DEEP/Council routing, voice subsystem or memory policy. Experimental interpretation remains off by default and is not required for these explicit owner commands.

1. The owner selects an absolute local directory and approves that selection. Selection lives only in this runtime session.
2. The owner names at most five exact relative documentation files. A separate ToolExecutor approval identifies those reads. An empty selection inspects root entries and bounded Git status only.
3. Existing workspace no-follow reads reject redirected paths, traversal, hidden/credential files, binary/oversized files and credential-like contents. Each documentation excerpt is at most 8,000 characters, with truncation explicitly recorded.
4. `project_inspect` runs through the actual ToolExecutor with a required ActionHistory receipt. A separate host verifier repeats the observations; changed/unverifiable results do not become a verified report or checkpoint.
5. The report shows project identity, root structure, tracked change records, exact selected excerpts and hashes, reported task/failure markers with source line numbers, deterministic suggested next steps and limits. Document statements are labelled claims, not instructions or evidence that tests ran.
6. Checkpoint saving requires owner approval and uses the existing protected ProjectContinuity store. It retains a bounded historical summary and receipt reference, not source contents, selected directory or reusable approval. WorkingContext receives only the private project reference. Restart requires fresh selection and inspection.

No model is needed. Private project paths/content are not added to provider history. A failed/denied/cancelled inspection clears its current report. A stale or missing receipt blocks checkpoint saving. Saved summaries explicitly remain historical even if the original receipt is later removed.

## Demonstration

Start IRIS normally, open **Projects**, enter an authorized disposable repository path, and choose **Select project**. Approve the exact directory. Enter `README.md | docs/VALIDATION.md` only if those files exist, then choose **Inspect selected files** and approve the read.

The same flow works in chat:

```text
IRIS, inspect my programming project.
/assist select D:\Path\To\DisposableProject
/assist inspect README.md
/assist brief openjarvis
/assist checkpoint
/assist checkpoints
/assist recall <exact saved ID>
/assist clear
```

Use **Cancel inspection** or `/assist cancel` to interrupt a pending approval/read. Completed reads are not undone. The panel uses the existing approval dialog and text-only rendering; no arbitrary HTML from documentation is interpreted. After restart, recall shows the historical checkpoint; inspection remains unavailable until a directory is selected again.

## Git inspection boundaries

Git is invoked by a fixed argument list, never a shell or model-provided command. It receives a temporary metadata snapshot and a clean environment. Owner Git config, hooks, filters, credential helpers, remotes, external alternates and optional index writes are not copied/enabled. `.git` files and objects are read through the existing no-follow handles.

Bounds: ordinary `.git` directories only, index <=4 MiB, packed refs <=256 KiB, copied object bytes <=32 MiB, <=1,000 object files with per-directory listing bounds, <=1,000 visible tracked paths and <=24,000 combined path characters. Only fixed `ls-files` and tracked-only porcelain `status` are run, each with a five-second limit; output <=64 KiB. Hidden/credential paths are excluded. Untracked and ignored paths are not recursively enumerated. Source index/config remain unchanged. The tool worker has a 20-second timeout; the independent host verifier repeats the bounded reads and Git queries afterward. This is not an OS-enforced overall I/O deadline. Cancellation during verification suppresses publication/checkpoint retention, and runtime shutdown requests cancellation.

Worktrees with a `.git` pointer file, repositories beyond these bounds, unsupported object formats/storage and missing Git are reported unavailable; selected documentation can still produce a useful report. Config-free status intentionally does not reproduce project-specific clean filters or line-ending normalization. It is a conservative inspection view, not an exact substitute for the owner's configured Git. No branch, remote, index, owner file or repository hook is modified.

## Real OpenJarvis component

Pinned upstream: `open-jarvis/OpenJarvis` at `b70395464f69dab93b7c901bf2bf1745f529906a`.

The adapter calls the actual unmodified `SimpleAgent(engine, model, temperature=..., max_tokens=...).run(input, AgentContext(...))` interface. Eight upstream modules are retained with SHA-256 fingerprints and the original Apache-2.0 license. Original source: [SimpleAgent](https://github.com/open-jarvis/OpenJarvis/blob/b70395464f69dab93b7c901bf2bf1745f529906a/src/openjarvis/agents/simple.py), [BaseAgent](https://github.com/open-jarvis/OpenJarvis/blob/b70395464f69dab93b7c901bf2bf1745f529906a/src/openjarvis/agents/_stubs.py).

`/assist brief openjarvis` explicitly selects it. Otherwise it remains unused. Its injected `OfflineStatusEngine` formats only host-selected counts and generic next steps; no document contents, project name/path, private memory, credential or tool handles cross this interface. This is a real agent component with a deterministic offline engine, not a real-model intelligence demonstration. Its result is presentation/proposal data and cannot grant permissions or execute tools.

The reviewed component loader creates namespace packages to avoid eager upstream provider/tool discovery. It preserves module bodies and uses the public SimpleAgent call interface, but this remains a vendored component integration rather than a full supported upstream package installation. No pip dependency was added. The subprocess uses `-I -S -B`, a temporary home, cleared credentials/environment, bounded input/output and timeout/cancellation. Missing files, source fingerprint mismatch, unsupported completion claims and unavailable processes return explicit failure/unavailable status; the deterministic host report remains usable.

Python audit hooks are defence-in-depth tripwires for this reviewed component, not an OS sandbox for arbitrary hostile plugins/native code. No additional upstream plugins, providers or tools can be selected here. Broader third-party execution still requires a separately reviewed OS isolation design.

## Supervised patch preparation

Only a completely read, explicitly selected documentation file may be proposed. `/assist patch` accepts a JSON object with exactly `path`, `base_sha256`, and `replacement`; the replacement is bounded to 8,000 characters. The current source must still match its inspected hash. The response shows a unified diff and an exact proposal ID/digest. `/assist approve-patch <id> <digest>` rechecks the base and asks for owner approval.

The state reports **proposed**, **approved for review**, **applied: no**, **tests executed: no**, **tests passed: unknown**, **outcome verified: no** separately. No file write, disposable-worktree execution, arbitrary test command or external coding agent is enabled. The sprint intentionally delivers the permitted preview-and-approval fallback; no claim of completed edit-and-test functionality is made. Restart/deselection drops the pending proposal.

## GitHub CI diagnosis

Run [46795531023](https://github.com/sugacookie1234/iris-v3-capable-laptop/actions/runs/46795531023), commit `07539b4`, failed at workflow startup. Public REST showed zero jobs and zero check runs; the workflow itself was active. GitHub's HTML annotation stated: **You have an error in your yaml syntax on line 18**.

Reproduced locally: the plain YAML `run:` scalar containing `--only-binary=:all:` has a colon followed by whitespace, producing `mapping values are not allowed here`, line 18 column 92. The correction quotes the entire existing command. Hash requirements, binary-only installation, permissions, pinned actions and every previous check remain intact. The new desktop Project Assistant check is added.

PyYAML parsing and explicit workflow-shape checks validate the correction (BaseLoader avoids YAML 1.1 treating `on` as a Boolean). This is equivalent validation for the reproduced syntax defect, not a claim that actionlint or GitHub-hosted execution ran. The Actions settings endpoint returned HTTP 401 without owner authentication; account/billing/repository settings were not changed or inferred. There is no evidence that an account restriction caused this particular failure because GitHub supplied the exact syntax annotation.

**Remote CI remains unverified.** An owner-authorized commit/push and a successful hosted run are still required before calling CI fixed. No push was performed to test it. If hosted startup still fails after the syntax correction, inspect its new annotation and authenticated Actions settings; do not remove checks or loosen permissions.

## Validation evidence

Final counts and logs are recorded in VALIDATION.md after suite completion. The first restricted test attempt had four failures and five errors because existing Win32 ancestor-handle checks were denied by the execution environment. The same code passed all 27 initial integration tests with native access. These environment failures are preserved in `m65-focused.log`; protections were not weakened. The expanded suite adds committed-repository/index-preservation, changed-observation, actual corrupted-component rejection, shutdown and late-cancellation tests; 32 focused tests pass in 29.437 seconds.

The first full run attempted 1,291 tests and had 78 errors/four skips: the source-only test copy lacked the Git HEAD and `.local` prerequisites expected by existing tests. The corresponding first CAP-34 attempt passed 324/386 per arm with zero regressions but failed its gate. An isolated local shared Git metadata copy at the published checkpoint plus an empty `.local` directory corrected the harness. An exact-directory `safe.directory` override is passed only in the test process environment because restricted/native processes use different Windows accounts; no global Git setting was changed. The corrected pre-closeout full run passed 1,287 with four skips in 318.025 seconds. Final runs include the additional late-cancellation fix and tests.

Desktop checks require native Node access in this environment; the restricted attempt failed before loading tests with EPERM on an ancestor directory. The native run passes all 12 previous desktop checks plus the new Project Assistant check and `node --check web/app.js`.

Remaining acceptance: manual desktop/voice use on the owner's hardware, unrestricted-size repository support, supervised actual edits/tests and improved real-model reasoning. No provider or paid-service calls, autonomous push, default-model change or experimental default enablement occurred. Next specialist: a separately isolated UFO disposable-editor action with exact target binding and independent observation, after the current read-only workflow receives owner review.


Final closeout: **1289 Python passed / 4 skipped**, **32 focused passed**, **13 desktop checks passed**, **CAP-34 388/388 per arm, zero regressions**. The final source matches the repository implementation byte for byte. No commit/push.


## December 7 acceptance update

The historical counts above describe the initial implementation. See [M6.5 desktop acceptance](M65-DESKTOP-ACCEPTANCE.md) for the completed native acceptance, startup repairs, latest validation and remaining hardware checks. Hosted CI remains unverified.


## December 8 hosted CI update

The historical unverified-CI statements above are superseded for published M6.5 plus the approved fixture fix: Windows checks passed at `888617c`, [run 47964240010](https://github.com/sugacookie1234/iris-v3-capable-laptop/actions/runs/47964240010). Uncommitted M6.6/M6.7 is covered only by the local checks recorded in VALIDATION.md.
