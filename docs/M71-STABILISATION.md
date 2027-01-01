# M7.1 stabilisation (31 December 2026)

What changed after the 31 December audit, how it was checked, and what is still unproven.
Evidence labels: UNIT / INTEGRATION (stand-ins), LOCAL LIVE (real window, processes, apps or free model on the
Dell Latitude 7490 with made-up data), OWNER ACCEPTED (nothing here yet).

## A. Starting, stopping and crashing
- `iris/desktop/lifecycle.py` records each run in `.local/lifecycle.sqlite3`: started, ready, stopped, crashed, ended from
  outside, or "ended without a normal stop". An ending nobody saw is never called a normal stop.
- `start-iris.bat` now starts the supervised copy, so a crash is restarted a limited number of times. A dead display is reloaded or reported.
- A bad ending is shown when the window opens. "What happened last time?" and `python -m iris.desktop.lifecycle` also tell you.
- LOCAL LIVE: `scripts/lifecycle_check.py`, 11 of 11.

## B. Text other people can write
- Cause: the warning depended on a hand-kept list of tools in the Claude Code connection only. The calendar and briefing were missing
  from it, and IRIS's own chat had no warning at all.
- Each tool now states whose words it returns (`ToolSpec.outside_text`). For ten minutes afterwards, any change that asks for approval
  names the source, for example "I recently read your calendar". A test fails if a new reading tool does not say.
- After outside text was read, a weather lookup accepts only a place you named, so planted text cannot send words out that way.
- Limits: the Claude Code connection has no such place check. The warning helps you decide; the approval is the protection.

## C. Backups
- The backup now also holds conversation history, reminders and email watches, with a checksum and version for each. Version 1 archives still open.
- Restored records start nothing: watches are off, queued texts suppressed, running jobs marked interrupted. The restore lists what must be reconnected.
- Fixed: restored notes jobs left readable text in unused database space (258 fragments in the reproduction, none after).
- Two Windows accounts were simulated. A restore on a second real computer has not been done.

## D. Free only
- `iris/spending.py`, enforced where every provider request is counted (`ProviderUsage.reserve`), before the network. Metered and
  unknown-cost requests are refused; there is no setting that turns this off.
- "Allow 5 paid searches today" (or speech recognitions, voice replies, text messages, phone calls, model requests; up to 500, up to
  31 days) asks for approval, then stops at that number or date. "Stop paid requests" ends it. Paid requests are never retried.
- **Web search** is therefore off until allowed. **Fish speech recognition** is a paid model, so speech is recognised on the laptop
  until allowed. The Fish voice uses the `s2.1-pro-free` model and is unchanged.
- `IRIS_FREE_PROVIDERS` lists other AI hosts the owner has confirmed are free.
- Limits: "free" comes from the provider's own model name. IRIS does not read real charges and cannot cap a bill.
- Council review shows the number of requests and says when all roles are the same model.

## E. What IRIS says about itself, and memory
- "What can you do?", "Can you read my emails?", "What requires my approval?", "What have you actually tested?" and "Why can't you do
  this?" are answered from the running copy. Tested means a receipt on this laptop.
- The empty history on 31 December: the feature was on and nothing had been said since 23 December. Exchanges are saved one by one; a real
  process ended abruptly kept its conversation. A history that cannot be opened or saved to is now reported rather than hidden.
- Forgetting a fact now also removes past exchanges that state it. Before, it could come back from the history.
- "What if the rate were eight percent?" after an ordinary conversation reached a fixed reply; it now reaches the model.
- Commands handled on the laptop (opening apps, reading notes aloud) stay out of the history on purpose: it is sent to the cloud model.

## F. Live scenarios
`scripts/scenario_check.py --calculator` runs memory, free-only search, capability answers, a planted calendar event, follow-up
questions, backup and Calculator with the real runtime and the free model.
- First run: 12 of 13. It found the follow-up, forgetting and Calculator faults above and below.
- Calculator control could not work on this laptop: finding its window took 8 to 10 s against a 5 s limit, because the helper read the
  path of every process. It now takes about 2.6 s; the limit is unchanged. Notepad uses the same step, so it was probably affected too,
  but was not tried. Explorer uses a different step.
- Three calculations in the real Calculator were right (84, 12, 1,000), driven through the adapter. The full approved workflow was
  not completed after the fix, because a Calculator that may be the owner's was open and IRIS rightly refuses then.

## Not proven
Real microphone, "Hey Jarvis" and spoken approval by the owner; email, school sites and phone calls (not set up); Notepad and
Explorer control; restore on another computer; anything on the OMEN.

## Test record
- Full suite, in order: 1,804 tests with 22 failures and 37 errors (free-only rule against synthetic providers, and a real fault in
  replies once a memory was saved); 1,816 with 1 error; 1,818 clean; 1,819 clean. 4 skipped each time.
- Live scenarios: 12 of 13, 11 of 12, then 12 of 13. The Calculator step is the one that failed each time; see F.
