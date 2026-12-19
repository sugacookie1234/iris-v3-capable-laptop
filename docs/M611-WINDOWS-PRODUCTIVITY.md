# M6.11 — Windows Productivity & Integrated Automation

Implemented December 13; final validation December 14, 2026. Implemented three connected, approval-gated workflows in the existing Projects interface. **Native Windows 11 acceptance remains PENDING.** No live application was launched, read or controlled during this sprint. Do not describe fixture success as real Windows success.

## Delivered user workflows

| Capability | Implemented behavior | Actually exercised here |
|---|---|---|
| Notepad | New disposable document or exact replacement/unique-span edit; UIA document/selection observation; bounded native Rich Edit replacement; UIA Save invocation; independent saved-file and editor verification | Controlled application adapter, real temporary files, selection/stale-target/closure contracts. Actual modern Notepad provider untested |
| Calculator | Two bounded nonnegative integers with addition, subtraction, multiplication or finite division; fixed UIA button IDs; actual display compared with Decimal arithmetic | Deterministic arithmetic and controlled display/identity fixtures. Actual Calculator untested |
| File Explorer | Open new window to approved disposable root, navigate within it through Windows Shell, verify exact HWND/process/folder; bounded file search and metadata | Controlled Shell adapter; real no-follow file/search checks. Actual Explorer untested |
| Project integration | Inspect the explicitly selected project's small README using existing Project Assistant approval/receipts; approve a disposable copy; open/find/edit that copy through the above workflows | Actual ToolExecutor approval, disposable copy, checksum, search, receipt and historical-recall integration with temporary source/store; original stayed unchanged |
| Assistant and UI | Deterministic natural commands, structured previews, one-click Review and run, existing final approval dialog, cancellation, progress and completed-step evidence | Runtime and mock-DOM integration; no native IRIS UI acceptance or real-model understanding claim |

This is not another simulation-only entry point: the production handlers call the UIA/Shell broker and native Windows APIs. The separate `SimulatedAutomation` is used in offline fixtures and reports `mode=simulation`, `state=simulated`; the real receipt verifier rejects it. Usable native acceptance must still be established by a human-authorized Windows 11 run.

## Windows 11 compatibility approach

M6.10 rejected Windows 11 because its classic `Edit` control/PID ownership assumptions did not safely cover packaged Notepad's process and tab reuse. The new path does not remove that gate or repurpose the old adapter. M6.10 remains unchanged and available only on its supported classic Windows builds.

The new broker resolves installed Microsoft Notepad/Calculator package executable paths with the expected publisher ID, binds application PID/executable/start time and native window identity, and checks identity again before interactions. System launchers are fixed in host code. Notepad filenames include a random 32-character disposable-workspace identity, so a same-named owner document is not selected. Modern selected tabs must match that exact filename; a classic title path is supported only when there are no tab controls. Only one visible UIA TextPattern editor owned by that process is accepted.

UI Automation TextPattern supports text and selection but is not a general write API. For a UIA-resolved native editor with an explicitly supported Rich Edit/Edit class, IRIS rechecks native child ownership, full text and the exact selection, then sends the fixed `EM_REPLACESEL` message to that child only. There are no global keystrokes, clipboard changes, shell snippets, arbitrary input sequences or foreground-target fallbacks. UIA reads the result independently, then the English File/Save menu is invoked; a fresh file read must match before the receipt can verify. External disk changes before Save are refused.

**Compatibility limits:** actual modern Notepad's control class, selected-tab labels, native child handle, TextPattern behavior and Save menu must pass these runtime checks. Notepad versions with unsupported controls, ambiguous editors, markdown rendering that changes observed text, different menu labels or no native text boundary stop without fallback. No settings are changed to force compatibility. English Save/display labels are supported initially. This is a Windows 11-capable implementation path, not evidence that the particular installed Windows 11 application has passed.

Calculator refuses any existing Calculator process, including minimized/background sessions instead of clearing the owner's calculation. It supports a new direct package window or its system ApplicationFrameHost frame, with retained process start identities. Every button invocation revalidates the binding. UIA IDs are fixed to digits, Clear, the four operators and Equals. Unsupported modes/layouts/locales fail closed. Division with recurring/overlong decimal output is rejected before launch.

Explorer uses Shell window identities and observed filesystem locations, not window-title inference. New-folder opening requires a new matching window; navigation requires the exact prior HWND/process/start time/location. A delegated/reused or ambiguous window is not silently accepted. Search uses the same no-follow, single-link-file host filesystem boundary, within only the approved disposable root; it is not an unrestricted Explorer search box.

## Scope, authority and recovery

- No workflow runs on startup. Each explicit request produces a preview, then a bound Review and run button, then the existing host approval dialog. Digests remain internal; stale/replaced/used previews cannot run. No permissions or workspace scope survive restart.
- No model supplies commands, UI selectors, native messages or executable arguments. Council is preserved for later model acceptance. These routes are deterministic; no inference was performed.
- The disposable workspace is generated under the system temporary directory. Notes use simple `.txt`/`.md` names prefixed with the workspace ID; the exact path and content appear before approval. The root contains a `docs` subfolder for navigation. No arbitrary root path can be submitted to these tools.
- Project import reads only the already-selected project's `README.md`, with separate existing inspection approval, a 2,000-character bound, and a fresh source hash check at copy time. No project scripts, installs, source edits or other owner files are exposed. File search is bounded to 3 levels/30 directories and the existing directory-list bounds; metadata includes relative path, size, modification time and SHA-256.
- Step receipts distinguish attempted and completed steps, final verification, real/simulated mode, process/window identity and result hash. They retain no raw document text. The host independently verifies file state and deterministic arithmetic before issuing completion claims. Application UI observations come from the reviewed broker, not a model.
- While approval is open, Decline or Escape cancels the action. After approval, the Projects Cancel button and the deterministic cancellation command bypass busy locks. Worker termination closes the bounded broker's Job Object, stopping further broker input; launched apps and completed files may remain. Cancellation is not rollback. No automatic retry or close/delete operation exists.
- Progress differentiates waiting for approval, executing the exact approved operation and final outcome. Individual step evidence appears with the final receipt, not as a live streamed trace. After restart, history is explicitly historical and does not restore authority or assert current window state.
- An unresponsive UIA provider, unexpected app closure, changed tab/editor/file, mismatched result or failed audit leaves an unverified/partial outcome. Inspect the reported disposable path manually before a new preview. These are reviewed-host boundaries, not a sandbox against a hostile same-user process or compromised Windows installation; physical interference during UI operations remains a live-acceptance concern.

## Owner demonstration — no internal command construction

Only do these live application steps when the owner explicitly authorizes hands-on acceptance. Restart IRIS to load this update, then use its existing Projects panel. Leave Chrome untouched. Use non-sensitive disposable content; no microphone is required.

1. In **Projects**, choose **Create demo workspace** → **Review and run this action** → review the final dialog and Approve. Confirm a verified file-only receipt and its exact new folder. First try Decline once and confirm there is no effect and the preview cannot be reused.
2. Choose **Open disposable project folder** in the result. Review and approve. Require verified Explorer HWND/process/location, not merely a successful launch request. Set Folder inside disposable workspace to `docs`, choose **Preview folder navigation**, review and approve; require the location to match. Return to `.` with another separately approved navigation.
3. Choose **Find README in workspace**, review and approve. Check the relative filename, byte count and SHA-256 against the disposable file. The UUID-prefixed filename is intentional.
4. In Text for disposable document, enter `IRIS Windows 11 proof`. Keep filename `note.txt`; choose **Preview Notepad document**, Review and run, then Approve. Require matching native editor text AND saved-file checksum with a real receipt. If provider capability checks fail, record **blocked/partial**, not success, and do not bypass them.
5. Enter `Windows 11` in Exact text to select and `productivity` as its replacement. Choose **Preview selected-text edit**, review and approve. Verify the saved file now reads `IRIS productivity proof`. Recreate the preview, modify the file manually before approving, and confirm the stale preview is refused.
6. Close any existing Calculator yourself. Enter `125 times 48`, choose **Preview Calculator**, review and approve. Require the actual display to be `6000` (grouping permitted) and a verified receipt. The deterministic calculation alone is not application acceptance. Close Calculator manually after the test.
7. To demonstrate the project chain, select a small disposable source project with a non-sensitive README using the existing project selection controls. Choose **Prepare selected project README copy**. Approve inspection, then review and approve the copy. Open the resulting folder, find README, put its new complete contents in Text for disposable document and choose **Preview README replacement**. Approve and verify. Confirm the original source README was never changed.
8. During a later pending action, use Decline/Escape while the dialog is open or **Cancel current Windows operation** after it closes. The natural command `Cancel the current operation.` reaches the same cancellation boundary. After cancellation or unexpected app closure, require a partial/unverified receipt and no silent retry.
9. Ask `What did you just do?` and compare the reported receipt/steps. Restart IRIS and ask again: the answer must identify historical evidence, with no resumed workspace/app authority. Manually close only test windows and delete only the reported test folders when finished.

Natural commands also include `Open Notepad and write this down.` (IRIS asks for the text, then previews it), `Calculate 125 times 48.`, `Open my project folder.`, and `Find the README in this project.` The latter two refer to the prepared **disposable copy**, not unrestricted access to the original selected project. If no copy exists, IRIS tells the owner to create/prepare one.

## Validation and preservation

Results are appended after the final runs in VALIDATION.md and this report. No native desktop/model acceptance is implied by the regression counts. Windows PowerShell 5.1 UIA assemblies, supported pattern types, constructor behavior and script syntax were checked without enumerating windows or sending input. All application behavior tests used explicit controlled/simulated adapters. The project-copy/search integration used actual temporary files and the real host approval/receipt flow.

Protected data, prior M6.6–M7.0/M6.10 work, original staging/index, HEAD/main, `tatus -sb` and model installation are preserved against the saved baseline. No commit, push, merge, model download/inference/training, microphone use or system-setting change. All model work remains paused until IRIS is running on HP OMEN. The prior M7.0 automation timeout and M6.10 test-environment failures remain historical evidence.

## Primary interface references

- [Microsoft UIA element acquisition and window binding](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-obtainingelements)
- [Microsoft TextPattern limitations](https://learn.microsoft.com/en-us/dotnet/framework/ui-automation/ui-automation-textpattern-overview)
- [Microsoft EM_REPLACESEL contract](https://learn.microsoft.com/en-us/windows/win32/controls/em-replacesel)
- [Microsoft Calculator result AutomationId source](https://github.com/microsoft/calculator/blob/main/src/Calculator/Views/Calculator.xaml)

These document APIs and upstream identifiers; they do not certify this machine's current application/provider behavior.


## M6.11 — Windows productivity sprint (final validation December 14, 2026)

Three approval-gated workflows now share Projects, deterministic chat routing and durable host receipts: UIA-based modern Notepad document editing/save/readback, bounded Calculator button/result verification, and restricted Shell/Explorer navigation plus file metadata. The existing Project Assistant can inspect an approved README, prepare a disposable copy, and hand it into these workflows. Review-and-run buttons preserve exact digest binding internally; no digest entry is required. Completed and attempted steps, identity and result hashes are retained; restart does not restore authority.

**Live Windows 11 acceptance remains pending.** Real temporary-file copy/search and host receipt flows were exercised; application interactions used controlled/simulated adapters. Installed Windows PowerShell 5.1 UIA types, constructors and broker syntax passed offline checks without window inspection. Unsupported providers/locales, ambiguous targets and existing Calculator processes fail closed. The old M6.10 classic adapter remains gated and unchanged.

Final Python: **1409 passed, 4 skipped (1413 run)**. Desktop: **16 checks passed**, plus app/Projects syntax. Focused before final background-Calculator safeguard: 55 passed; the safeguard and its fixture are covered by the final full run. CAP-34: **473/473 baseline, 473/473 candidate; zero regressions**. The earlier unchanged pre-safeguard full run also passed 1409 with 4 skipped, and CAP-34 passed 473 per arm. Final gates were rerun after the safeguard; earlier logs are retained. These counts establish contracts, not physical desktop or model reasoning quality.

See [implementation, exact owner demonstration and live limitations](M611-WINDOWS-PRODUCTIVITY.md). Evidence: `D:\I.R.I.S\m611-validation`. All local model work remains paused until IRIS runs on HP OMEN. No live desktop operation, Chrome interaction, model download/inference/training, microphone or system-setting change; no commit, push or merge.

The first final-snapshot rerun on December 14 was interrupted by a full C: drive and is not counted as a pass. Only this sprint's generated test copy/evidence were moved to D:, and subsequent test TEMP/TMP and logs were directed to D:. No owner files were deleted; the disk recovery itself changed no implementation, assertions or deadlines, and the interrupted log is retained. The earlier pre-safeguard full pass remains historical evidence; the final D: run supplies the final result.

The first D: recovery run passed 1409 tests with 4 skipped. A final review then added rejection of hard-linked files before reading/editing disposable documents; the existing containment test was extended without adding synthetic cases. The final Python, desktop and CAP-34 gates were run again on the final source after that safeguard. All earlier logs remain retained.

Final preservation: **2,535 protected hashes unchanged**; **4,631 baseline files** checked. Only the eight documented integration/documentation files intentionally changed; no unexpected changes. Original index/staging, HEAD/main, `tatus -sb`, prior work and model installation match their baselines. Delivered Python/web/test/broker source matches the final tested copy.
