# M6.10 — First Real Windows Control

December 13, 2026. Implementation and offline boundary validation; **live Windows acceptance PENDING**. No live app was opened, inspected or controlled during development. No claim of real Notepad success is based on these tests.

## Newly usable functionality

The existing Projects panel now offers a default-OFF **Notepad scratch-note pilot**, also available through explicit `/notepad` chat commands. It previews exact owner-supplied text, an exclusive disposable `.txt` path, fixed System32 executable and executable hash. Separate host approval creates that new file, launches Notepad for it and checks both the file bytes and native editor text. This is a small practical way to open a reviewed scratch note outside IRIS without a model, microphone or OMEN requirement.

The implementation is deliberately limited to classic Windows 10 builds 19041–19045. Windows 11 packaged Notepad can delegate to an existing app/window, so it is rejected **before file creation or launch**. Supporting that version needs a separately reviewed isolation mechanism. Windows 10 availability is not proof of hardware acceptance.

## Authority and evidence

- Session enablement and each exact action require separate owner approval. Preview creates no file/window. A changed/invalid preview invalidates the previous one; approved proposals are consumed even on denial or failure. Restart, shutdown, cancel and disable revoke session authority.
- Typed, immutable `ScratchPlan`: only create-new-file, launch-new-Notepad, read-file-and-window. No model command deserialization, shell, keyboard, clipboard, foreground input, arbitrary file selection, existing-window attachment, save shortcut, close action or fallback automation.
- Existing `ToolExecutor`, host approval dialog, required permission and mandatory `ActionHistory` receipt are reused. Commands stay local and out of model conversations. This capability is not registered with model/general planning tools.
- New folder and file use exclusive creation. Existing Windows path locks reject junctions/reparse points and prevent ancestor substitution while the operation runs. The fixed executable's hash is checked again under the path lock before launch. This is reviewed host code, not a defense against a hostile same-user process or compromised Windows installation.
- Observation retains the launched process handle, checks its executable path and liveness, selects only its single visible `Notepad` window and native `Edit` child with the same PID, and uses bounded read-only `WM_GETTEXT`. Delegation, missing/ambiguous windows, mismatched text, changed executable or interrupted work never yields verified completion. UTF-8 BOM file bytes and normalized window text have separate expected hashes.
- The real tool is named `notepad_scratch_real`; M6.6 remains `ufo_notepad_simulation`. Real returned evidence requires explicit real/non-simulated flags, exact plan digest, target/path, PID/window/control identity and both text hashes. Durable receipts store the host's existing argument/result bindings rather than raw text. There is no claim that UFO itself performed live automation; the old broad `LiveWindowsAdapter` remains denied.
- Cancel bypasses both the UI busy gate and runtime turn lock. The executor stops the worker; already completed file/launch effects may remain. The adapter also checks cancellation between steps when invoked with a callback. Cancellation is not rollback. Scratch text is stored in an ordinary plaintext temporary file: use non-sensitive text. Cleanup is manual and no automatic retry is offered.

Existing genuine Windows app-opening controls were inspected. Their generic executable/window observation does not prove ownership of a fresh disposable editor, so this pilot does not reuse that broader observer or alter its behavior. Chrome and all other controls remain untouched.

## Exact later manual acceptance

Run only when the owner chooses to authorize live desktop testing. Leave Chrome alone.

1. Start IRIS in automatic mode. In Projects, find **Notepad scratch-note pilot**. Confirm status is disabled. On Windows 11/other unsupported builds, preview must fail without creating a file or launching an app; record acceptance blocked, do not bypass the gate.
2. Select **Enable Notepad pilot** and approve the session dialog. Enter `IRIS M6.10 disposable proof` in Scratch note text. Select **Preview scratch note**. Confirm it shows only the System32 Notepad executable, a fresh `iris-notepad-<id>/scratch.txt` path, exact text and digest. There must be no new file or window yet.
3. Copy the digest to **Exact scratch-note digest**, select **Approve scratch note**, and first **deny** the host dialog. Confirm no launch/file and a non-success receipt. Reusing that digest must fail.
4. Create a fresh preview of the same text. Copy its new digest, select Approve, review the exact file/executable/text in the host dialog, then approve. Check the new Notepad manually. A pass requires matching text plus a verified `notepad_scratch_real` receipt and reported PID/HWND/control identity. Launch accepted, mocked output, or file creation alone is not a pass. Record OS build, Notepad version, receipt ID and result; do not capture personal windows.
5. Create another preview and open its approval dialog. Use **Decline** (or Escape) to cancel that action; the modal blocks the underlying Projects controls. Then select **Cancel and disable Notepad pilot** and confirm the old digest cannot proceed. After an approved action's dialog closes, the same button remains available while execution is pending. If cancellation happens after launch, retain the honest partial/unknown result and manually inspect the reported scratch path before retrying. Late-approval revocation is covered by automated boundary tests, not this manual click sequence.
6. Restart IRIS; confirm disabled. Close only the disposable Notepad windows manually and delete only the exact scratch files/folders reported by these tests. Do not use IRIS to close other windows.

Chat equivalent: `/notepad`, `/notepad enable`, `/notepad preview "IRIS M6.10 disposable proof"`, `/notepad approve <exact digest>`, `/notepad cancel`.

## Validation and preservation

Final results are recorded in VALIDATION.md. All new tests use fake launches/observations. Python tests ran in a separate source copy with temporary stores; desktop tests use mock DOMs, not live UI. Initial restricted-host checks could not obtain Windows path locks (3 errors); the unchanged focused suite passed with normal host access. Node's first restricted invocation similarly failed on filesystem access before running interface checks. These failures are retained, not counted as passes.

All earlier M6.6–M7.0 work is retained. The only pre-existing files intentionally changed are additive integration in runtime/app/Projects and appended documentation in the design index, capability tracker and validation log. Original bytes for these files and a baseline hash manifest are retained in the M6.10 evidence directory. Main, HEAD, staging/index, `tatus -sb`, owner protected data and installed model/runtime are checked separately. Nothing committed, pushed or merged.

**Local-model experimentation, downloads, inference and fine-tuning are paused until IRIS is running on the HP OMEN.** This supersedes the earlier M7.0 proposed next experiment; no model defaults or installation files were changed. The earlier M7.0 automation timeout remains a documented historical limitation.


### M6.10 final validation

- Full isolated Python run: **1394 passed, 4 skipped (1398 run)** in 262.686 seconds; unchanged implementation. Focused pilot/UFO/Windows controls/foundations: **52 passed**. Desktop: **15 checks passed**, plus app/Projects syntax. All desktop launches and observations in new tests were fakes; live/hardware acceptance remains pending.
- First full run: 1398 run, 152 errors, 4 skipped. Existing tests could not create Git fixtures with `missing config value GIT_CONFIG_VALUE_0` from inherited process configuration; evaluation tests also lacked HEAD metadata in the initial source-only copy. The second run used copied Git metadata and process-local `GIT_CONFIG_COUNT=0`, but 78 evaluation checks still failed because Git rejected the disposable copy under the different Windows test account. The final run used a process-only `safe.directory` entry for exactly the test copy; its child-process HEAD lookup was verified before running the suite. No owner Git configuration, source code, assertion or deadline was changed to obtain the pass. All three logs are retained. Restricted file-handle/Node-access failures are also documented in the milestone report.
- Existing M7.0's earlier automation timeout remains historical unresolved evidence; this pass does not establish its cause. No new hosted CI, real-model quality, native UI or hardware acceptance is claimed.
- Preservation checks and exact milestone-only diff: `D:\I.R.I.S\m610-validation`. Full model installation remains untouched; all model work is paused until IRIS is running on HP OMEN. No source commit/push/merge.

Final preservation: all **2,535 protected hashes** unchanged; **4,627 baseline files** checked, with only the six documented integration/documentation files intentionally changed. No unexpected changes. Original index, staging, HEAD/main, `tatus -sb` and all installed model/runtime files match their baselines. Delivered Python/web/test source matches the tested copy.
