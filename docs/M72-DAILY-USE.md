# M7.2 daily use (1 January 2027)

Ordinary requests to IRIS, run on the Dell Latitude 7490 (Windows 10, 8 GB) through its normal chat path. Only made-up data was used.

## What was exercised, and how

| Workflow | Simulated | Real application | Real model | Real microphone and speaker | External service | Owner accepted |
|---|---|---|---|---|---|---|
| Calculator: ask, approve, open, work out, read back, receipt | yes | **yes** | not needed | no | no | no |
| Notepad: create, edit, save, re-read, cancel, changed file | yes | **yes** | not needed | no | no | no |
| Explorer: open, move inside, find, refuse other paths | yes | **yes** | not needed | no | no | no |
| Conversation, changed figures, topic changes | yes | n/a | **yes** | no | model host | no |
| Remember, correct, forget; add and finish tasks | yes | n/a | **yes** | no | model host | no |
| Recovery after closing IRIS | yes | **yes** (start/stop) | **yes** | no | model host | no |
| Daily briefing with weather and missing sources | yes | n/a | **yes** | no | **Open-Meteo** | no |
| Obsidian notes: find, answer, create, add to | yes | files in a made-up vault | **yes** | no | model host | no |
| Speech recognition on the laptop | synthetic voices | **yes** (Whisper) | n/a | **no** | no | no |

In the live runs the approvals were answered by the test script. That shows the workflow works, not that the owner accepted it.
Commands: `scripts/workflow_check.py` (opens windows, so not while somebody is working), `scripts/conversation_check.py`,
`scripts/scenario_check.py`, `scripts/lifecycle_check.py`. The voice steps for the owner are in [VOICE-CHECKLIST.md](VOICE-CHECKLIST.md).

## Faults found and fixed
- **Calculator failed whenever nobody was at the laptop.** The screen had timed out, and Windows freezes Store apps while it is off. After
  an approval IRIS now wakes the screen (a pointer movement of zero distance) and keeps it awake for the task. A locked laptop is refused.
  This very likely explains the M7.1 Calculator failures too.
- **Calculator that was already open** is excluded by process and window; only a new one is ever used.
- **Notepad** could not be controlled here: Windows hides file extensions in the title, and PowerShell did not load the classic control providers.
- **A plain request now needs one approval**, which shows the exact sum, text and file. Refusals say which check stopped them.
- **"Forget where I study" was answered "I won't bring it up again" and nothing was forgotten.** Corrections and "put that on my list" had the
  same fault. `iris/desktop/record_requests.py` now makes the change first and writes the reply from what was stored. The model only
  points at a record and quotes the owner; the program checks both. Deleting asks; the rest can be undone.
- **Forgetting left copies**: older versions of a fact, the Activity list, and past conversations when the Memories panel was used. All go now.
- **Saved facts were left out** of messages classed as operations or companion talk.
- **Briefing**: waiting reminders and weather added. A calendar that cannot be read, or was last downloaded over three hours ago, is
  named. It is no longer reported as an empty day, and no longer stops the whole briefing.
- **Lost replies**: the window collects a reply lost on its way and never sends the message twice. A provider that only sends
  "still working" is given up on after a fixed time.
- **Speech recognition could not load** beside IRIS on 8 GB. It now takes about 390 MB instead of 2,355 MB, and the notes search model about 136 MB
  instead of more than 425 MB.
- **Claude Code connection**: after outside text was read, a weather place now needs the owner's yes in the IRIS window.
- **Free models**: if the provider reports a charge for a model named ":free", that model is treated as paid from then on.

## Times on this laptop
Replies: median 0.9 s, slowest 6.9 s (23 messages). Calculator 12 to 13 s, Notepad 19 to 23 s, Explorer about 6 s, file search about 1 s. Those app
times are from before the shared helper below. Speech: median 2.9 s, slowest 7.5 s, 19 of 20 synthetic phrases exact ("Spotify" was missed).

**Shared helper (after M7.2).** Every check used to start a new PowerShell (2 to 3 s each). One is now kept for the length of a single
approved action and closed with it. Each request still finds its window and checks its identity afresh, with the same 5 seconds, 10 CPU
seconds, 128 MB and output limit. After a late, missing or mismatched answer the helper is ended. A request that
only looks is asked once more by a new helper; button presses, selections, saves and folder moves never are.
The list of allowed program paths is read once per action. Seven read-only lookups at full load: 31.8 s before, with 4 refused at the
5-second limit; 5.6 s after, with none.
On real windows: Calculator 5.5 to 6.4 s, a new note 7.6 s, an edit 3.6 s, Explorer 2.9 s (last run; up to 11.7 s for Calculator at high load).

## Record of runs, failures included
- Workflows: Calculator 1 of 3 (screen off), then 3 of 3; Notepad and Explorer 10 of 12 (one script error, one unclear refusal); all 15 of 15.
- Conversation: 15 of 20, then 6 of 12 on the stricter memory and honesty part, 11 of 12, then 22 of 22. Notes and briefing 5 of 8, then 8 of 8.
  Some first failures were checks that were too strict or wrong; those were corrected, not the product.
- Scenarios: 10 of 11 (the script used the UTC date), 11 of 12 (a new approval lacked the outside-text warning), then 12 of 12. Start and stop: 11 of 11.
- Full suite: 1,854 with 1 error (a stand-in connection that never ended), then 1,856 with 1 failure: a project-copy test that waits 7 seconds
  missed it while the laptop was at 87% load. That test file then passed three times out of three. Its limit was not changed.
- Full suite with the shared helper, IRIS open and the laptop in use: 1,861 with 1 failure and 5 errors. The errors were one test whose
  20-second PowerShell list of installed apps timed out; the failure was a local connection test. Both files then passed alone (25 tests).
- The same again with IRIS closed: 15 failures and 4 errors in 69 minutes instead of 23, mostly worker time limits, one of them in the new
  shared-helper test. Just afterwards the laptop had about 0.5 GB of memory free and nothing free on C:. Cause not proven.
- Found by these runs and fixed: when Windows was slow to list the installed apps, "open ..." ended in an error. It now goes on to the
  conversation, as it already did when the list could not be read.
- After a restart with the Windows memory file moved to D: (13 GB free on C:, 1.1 GB of memory free) and IRIS open: 1,862 tests in 587 s,
  no failures, 4 skipped. This fits the overload explanation but does not prove it.
- Workflows with the shared helper, somebody using the laptop during at least part of it: 12 of 15. Explorer failed twice: it looks for the
  new window a fixed number of times, and quick looks had cut that wait from several seconds to under one. Notepad and Calculator opening had
  the same fault. All three now wait at least 8 seconds.
- In the same run one Calculator answer did not match, and IRIS refused to report it. Cause not found: the same sum was right four times out
  of four afterwards. Four further tries gave no result because lookups passed 5 seconds (soon after: load 100%, 322 MB of memory free).
- With the longer wait: 14 of 15. One Calculator lookup passed 5 seconds while PowerShell was starting (load about 80%), before anything was
  opened. With lookups asked once more: 15 of 15, and eight separate Calculator sums all right. The mismatch above has not come back; its
  cause is still unknown.
- Full suite on that code, IRIS open: 1,863 tests in 501 s, no failures, 4 skipped.

## Not done
- No person has tried the microphone, wake phrase, double clap, spoken approval or interruption with this version.
- Speech in background noise, and with real recorded speech, was not measured: the run was stopped so it would not slow other work.
- Notes written through Notepad are disposable files. Use "make a note in Obsidian" for anything to keep.
- Email, school sites and phone calls are not connected. Nothing was tried on the OMEN or on a second computer.
- The cost check sees a charge only after the provider reports it, so one charged request could happen first.

## Location messages and sums in words (2027-01-01)

- Location: when Windows refuses, IRIS reads (never changes) the three Windows location switches and names the one that is
  off. A failed lookup is retried after 20 seconds instead of 15 minutes. On the owner's laptop the device-wide switch is off:
  Windows Settings > Privacy > Location > Change, under "Location for this device is off".
- Calculator: whole numbers below a million can be said in words ("twelve times seven").
- Verified: the related automated tests and the dashboard page check. Full suite, 2027-01-02: Ran 1868 tests in 833.706s, OK.
  Not tested: a real location with the switch on, and the spoken sum through the microphone.
- "What's the date today?" and "What's the volume?" are answered without the model. "Turn the volume down a bit" lowers it by
  10, after the usual approval. Checked with a stand-in for the speaker, not the real one.
