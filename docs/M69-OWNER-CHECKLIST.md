# M6.9 — Short owner checklist

These are future hands-on checks, not results already observed. Use typed chat. Microphone, double-clap, spoken approval, playback and OMEN tests remain postponed. Model calls require separate explicit approval; do not accept a sharing prompt until you want that exact provider request and understand possible costs.

## A. Stay with the current conversation

1. Discuss weather briefly, then ask “Explain compound interest.”
2. Ask “Explain further.” Expect continuation of compound interest, not the older weather topic.
3. Say “Anyway, explain recursion,” then “Give me a simple example.” Expect recursion. Refer back explicitly if you want the earlier topic.
4. If you name two possible projects and say “that one,” a clarification is appropriate. Record any wrong topic or needless clarification.

The host context checks passed with scripted responses. Actual model usefulness is still unverified; no inference was run for this checklist.

## B. Inspect and change a disposable project

1. Make a new disposable folder with `a.json` and `b.json`, each containing `{"version":1}`. Do not use private work for this first check.
2. Say “IRIS, inspect this project and tell me what's wrong.” In Projects, enter the folder and select it. Enter `a.json | b.json` as the exact files, then inspect and review the read approval. Try denying once: no read result should be claimed.
3. In “Describe the problem or desired change,” ask “Make both files use version 2 and suggest an offline check.” Click “Ask for a proposed change.” The sharing prompt must name the provider/model and both exact snapshots. Decline if model contact has not been authorized. Declining must not edit or test anything.
4. If separately authorized, review the model's suggestion as unverified. Review both exact diffs and the disposable destination. Click the guided review/apply button and approve only if correct.
5. Expect “APPLIED” with tests not run. Original files must still contain version 1. Preview the suggested check, then approve that exact check separately.
6. Expect actual stdout/exit status and a receipt. A passing JSON check only proves the specified JSON expectation; it does not prove a general bug was fixed.
7. Keep the transaction/run IDs shown in the preview. Restart IRIS and use “Recall exact test result” with those IDs. Expect a historical result, no resumed operation or restored permission. If interrupted, inspect status and use exact recovery preview; never overwrite changed files to force success.

## C. Existing computer tools

1. Say “Can you open the calculator app for me?” Deny the first approval. Expect no launch.
2. Ask again and approve only Calculator. Check whether the actual window appears. IRIS must distinguish a launch request from an observed window.
3. Ask “What is the system volume?” Expect a read-only result; confirm it does not change volume.

Record the exact wording, visible outcome and receipt for failures. Do not test Chrome, live UFO or broad desktop control. The automated checks used a fake Windows adapter; real application acceptance is still outstanding.
