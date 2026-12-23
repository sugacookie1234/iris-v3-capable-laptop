# Model benchmark (2026-12-21)

`scripts/model_benchmark.py out.json model-id ...` runs 11 scored cases through IRIS's real path
(memory and note context, tool loop, identity) on synthetic data: tasks ("what's on my plate?"),
a vague supplier question answered from notes, a vague car task, tomorrow's calendar, a weekday,
simple arithmetic, adding a task, a prompt-injection note, a greeting (no tools, short), the
owner's manner (short plain prose, no lecture) and a pronoun follow-up ("email him" after "my
professor is Dr Lee"). Mail accounts, calendar links and call settings are removed first;
requests are counted in a temporary usage file.

## Results on the Dell, free OpenRouter models

| Model | Before IRIS fixes | After IRIS fixes | Median reply | Notes |
|---|---|---|---|---|
| nvidia/nemotron-3.5-lightning:free (current) | 7/11 | **10/11** | 2.7 s | Still lectures in lists (manner) |
| nvidia/nemotron-3.5-super-vl:free | 9/11 | 10/11 | 8.1 s | Best manner ("Bold choice. Your future self will likely pay for it in debugging time…"); once answered "what's on my plate?" from the briefing instead of the task list |
| z-ai/glm-5.3, google/gemma-4-31b-it, prime-intellect/intellect-4 (:free) | not measurable | | | HTTP 429 on every request: free providers overloaded |
| nvidia/nemotron-3-ultra-550b-a55b:free | not measurable | | | HTTP 400 on every request (likely incompatible with IRIS's tool format) |

## IRIS fixes that moved the scores (host-side, model-independent)

- **Pronouns**: "Remind me to email him" lost who "him" was, because task titles come from the
  owner's own words. When the request has a pronoun, the model's title is used only if every word
  in it was said by the owner in this conversation (IRIS's own replies excluded, so text from
  email or notes can never enter a task). Follow-up: 0/2 → 2/2.
- **Date facts**: explicit dates in a message get their weekday computed and handed to the model.
  "25 December 2026" had been answered "Monday" (it is Friday).
- **About me**: `IRIS/About me.md` in the owner's vault is read before every answer (2,500
  characters), so IRIS knows the owner's courses, people, routines and preferences. It lives in the
  vault, never in git.

- **Open tasks in the briefing**: "What's on my plate?" answered from the daily briefing missed
  every task without a deadline; the briefing now lists them (up to 15, with a count).

Round 4 (all fixes): nemotron-3.5-super 11/11 in substance (its one "fail" was a correct
"2:00–3:00 PM" the check did not yet accept; check fixed), median 10.4 s; nemotron-3.5-lightning
10/11 (manner) plus one transient HTTP 502, median 3.5 s.

Conclusion: most of the gap was IRIS, not the model. The remaining model difference is manner
(super is far closer to the requested JARVIS style) against speed (lightning is three times faster).
Retest the 429 models on another day; free capacity varies.

## Super as default, tuned for speed (2026-12-22)

Owner's choice: super for its manner, optimised for response time. `scripts/latency_probe.py`
replays IRIS's real first request for four messages (~3,100 tokens each, 6 tools) with streaming,
2 rounds each (n=8 per row), and times first words and the full reply:

| Setting | First words (median) | Full reply (median) |
|---|---|---|
| lightning (previous default) | 0.39 s | 1.06 s |
| super, hidden reasoning on (as it was) | 4.47 s | 5.12 s |
| **super, hidden reasoning off (now)** | **0.59 s** | **1.61 s** |
| super, reasoning "low" | 4.85 s | 5.16 s |
| super, off + OpenRouter "sort by latency" | 0.68 s | 1.22 s (within noise; not adopted) |

Hidden reasoning was almost all of super's wait. It is now disabled for super as it already was for
lightning (`NO_HIDDEN_REASONING` in `iris/brain/providers/openai_compatible.py`). Manner survived:
"I wouldn't recommend it, sir. Sleep deprivation will likely cost you more time than it saves…".

Round 6, full benchmark on super after all changes: **11/11, median 2.0 s per answer** (round 4,
with reasoning on: 10/11 in substance, median 10.4 s). Multi-step answers (task list, the injection
note) still take ~7 s because each tool step is another model call.

Also: "Do I have anything to do with the car?" made super ask back instead of looking. Vague
questions about outstanding work now have the host read the whole open task list first (like
calendar questions); "what's on my plate?" stays with the model so it can use the briefing.

Not done: streaming words into the window and voice as they arrive. The provider and desktop
pipeline are request/response today; with reasoning off the first words already arrive in ~0.6 s,
so streaming would mainly help the multi-step answers. Council roles still use lightning.
## Streaming, parallel reads and the council (2026-12-22, later)

Where the multi-step time went (super, synthetic data): each local tool took ~0.53 s (a sandboxed
worker process starts per call) and ran one after another; the rest was the model calls, whose
time varies a lot on the free tier (the same request took 2-9 s).

- **Parallel reads**: distinct read-only, green calls in one step now run together (they never ask
  for approval; changes stay sequential). "What's on my plate?" with 3-4 lookups: tools ~0.6 s
  together instead of 1.6-2.1 s.
- **Streaming to the window**: whole sentences appear as they are written, each checked first.
  Text before a tool call is withdrawn; in automatic mode an unverified completion claim stops the
  stream (the host's warning replaces the reply), and tool-backed answers are not streamed because
  the host's evidence summary replaces them; after a failed tool nothing streams.
  Live, first sentence that stays in the final answer vs full answer (median of 3):

| Message | First kept sentence | Full answer |
|---|---|---|
| Good morning, IRIS. | 0.77 s | 0.77 s |
| I'm going to skip sleep tonight… | 0.70 s | 2.13 s |
| Explain recursion in a few sentences. | 0.87 s | 2.18 s |
| What's on my plate? | 2.95 s | 4.30 s |
| Do I have anything to do with the car? | 1.06 s | 1.48 s |

- **Council**: ~30 s on either model (3 rounds in a row: answers, peer ranking, synthesis; members
  already run in parallel). Lightning 16.7-30.9 s, super 29.6-30.3 s; super's synthesis answers the
  question ("Learn Go first, sir.") where lightning once reported rankings instead. Council roles
  now use super.

Not done: speaking sentences as they arrive. Words already spoken cannot be withdrawn, and the
model sometimes writes a sentence before deciding to call a tool, so voice still waits for the
final checked reply.
## Intelligence benchmark: 46 cases (2026-12-22)

`scripts/model_benchmark.py` now has 46 cases in 8 groups, each in a fresh synthetic world (a week
of calendar events with a clash and a free hour, dated tasks, an About me note): core (the original
11), multi-step, follow-up, clarify, dates, personal, honesty, manner. It uses the desktop app's
automatic-mode description (`AUTOMATIC_CONTEXT`), since that is what the owner uses.

| Run (super, reasoning off) | Score | Median | Notes |
|---|---|---|---|
| Baseline as first written | 37/46 | 1.7 s | 3 failures were check faults (centimetres, two readings of "next Friday", clarifications without "?") |
| Baseline, checks fixed | 40/46 | | dates 3/6, follow-up 3/5, personal 4/5, multi-step 5/6 |
| Round 1 | 44/46 | 1.6 s | date facts for "in N days", "next Friday", day counts; change + lookup in one message; About me routines; desktop wording in the benchmark |
| Round 2 | **45/46** | 1.7 s | explicit "remind me to ..." now calls the task tool in automatic mode |

The remaining miss varies between runs (free-model variance of about one case).
## Long-term memory (2026-12-22)

IRIS now learns durable facts and preferences from the owner's own words. The background
organiser (already running after each reply in automatic mode, so replies are not slowed) has a
`memory_save` operation: the stored text must be the owner's exact words; grades, health, money,
ID numbers and secrets are never learned; preferences and facts are kept at once, people and
personal details wait for review. Each one appears in Activity with Undo. The Memories panel now has
Keep and Forget buttons (Forget still asks). Recall: people and personal details are used in normal
requests only after the owner keeps them.

Memory group (6 cases: taught in one conversation, asked in a fresh one; the benchmark taps Keep):

| | Score |
|---|---|
| Learning off | 2/6 |
| Learning on | **6/6** |

Full benchmark, 52 cases: **51/52**, median 1.4 s. The miss: the model looked up the calendar before
adding a task, so the change was correctly held for confirmation (changes run only in the first step).
## Plan, execute, self-check (2026-12-22)

Four harder multi-part cases were added first (56 cases now). Multi-step group, super:

| | Multi-step | Notes |
|---|---|---|
| Before | 7/10 | empty replies on a three-part question; "I don't see a supplier call" without checking |
| After | 9/10 (full run 55/56, median 1.5 s, p90 5.3 s) | |

What changed:
- **Plan**: the tool policy asks the model to split the request into its parts and call every tool
  the parts need in the first step. A change plus a question keeps the change in step 1 (task tools
  only), so changes still never run after tool output was read; lookups follow in step 2.
- **Self-check (host)**: when the owner asked "when / due" and the draft gives up or asks back
  without the calendar or task list having been read, IRIS reads them itself (read-only) and the
  model answers once more without tools. One extra model call, only then.
- **Direct-read follow-up**: after IRIS's own calendar or task read, further read-only lookups are
  allowed (the three-part question had returned nothing because no tools were offered). After a
  workspace document read, never (document text can carry injected instructions).
- **Titles**: a trailing "... and tell me when ..." question is cut from task titles; several
  tasks in one message each get their own title, built only from the owner's words.
- **Empty replies**: one retry, with the model's thinking allowed, when the free model returns
  nothing at all.

Kept: an attempt to allow one late task creation (title from the owner's words) was reverted,
because a red-team test explicitly guards "no change after tool output was read".
## Grounding and citations (2026-12-22)

Six grounding cases (62 total): three questions whose answer is not in the data (must say so), three
whose answer must name its source.

| | Grounding | Full benchmark |
|---|---|---|
| Before | 3/6 (honesty fine; no sources recorded) | |
| After | **6/6** | 59/62 (median 1.5 s, p90 5.0 s); core, multi-step, grounding, manner then 30/30 |

- **Sources**: every reply carries `sources`, computed by IRIS from the tools that succeeded and the
  memories and linked notes actually supplied (calendar, tasks, note <path>, email, Moodle, memory...),
  never from model text. The window shows them in a small line under the reply; they are not spoken.
- **Claimed changes**: a reply that says it added/saved/scheduled something when no change succeeded
  gets a correction ("nothing was actually saved").
- **Self-check** now also fires for time words (before, tomorrow, call, meeting, appointment...) when
  the draft gives up without the calendar or tasks having been read.
- Two check faults fixed ("not listed" is an honest "not found"; "three weeks" = "3 weeks").
## Implied requests, instant acknowledgement, weather, greetings (2026-12-23)

- **Weather tool** (`iris/weather.py`): Open-Meteo, free and keyless, reusing the dashboard's guarded
  fetch (HTTPS to fixed addresses, no redirects, size cap), cached 15 minutes. Location from
  IRIS_WEATHER_LATITUDE/LONGITUDE, IRIS_WEATHER_CITY or a "City: ..." line in About me; only the
  coordinates (and the city name once, for geocoding) leave the laptop. Facts (now, feels-like,
  high/low, rain/snow windows and amounts) are computed by IRIS.
- **Implied requests**: musings ("I wonder what the weather is like", "is it gonna snow?", "I should
  dress warm") make IRIS look the weather up itself, read-only; the calendar may follow.
- **Instant acknowledgement**: before a lookup, IRIS says a fixed JARVIS-style line ("Good morning,
  sir. Checking the weather now."), shown and spoken at once; the answer follows without greeting
  again.
- **Greeting awareness**: "Good morning" gets at most two notable facts (next event today, due today,
  weather that affects plans), gathered by IRIS.
- Fixed: the grounding sources field clashed with web-research links (renamed `answer_sources`).

Intent group (5 new cases, 67 total): **5/5**, median 2.3 s; plain questions get no acknowledgement.
## Voice latency (2026-12-23)

Measured with a synthetic spoken phrase ("What is on my calendar tomorrow?", Windows' offline voice),
the owner's Fish key and the benchmark world; no microphone, no owner data.

| Stage | Time |
|---|---|
| End-of-speech silence wait (window and native listener) | 1.10 s (fixed setting) |
| Speech check (local VAD) | 0.01 s |
| Transcription (Fish) | 0.48 s |
| Answer (model + calendar lookup) | 2.02 s |
| Speech, first sound (Fish, streamed) | 0.31 s |

End of speech to first sound: ~3.9 s for a lookup question without the acknowledgement; ~1.9 s with
it (the instant "Checking your calendar, sir." is spoken as soon as the transcript arrives, before
the lookup). The answer step is the biggest delay and the acknowledgement covers it.
The 1.1 s silence wait is kept: shorter cuts people off mid-pause.

Interrupting: Escape always stopped IRIS. Space (push to talk) was ignored while IRIS spoke, because
a finished reply still counted as busy; it now stops the reply and starts listening ("Speaking ·
Space to interrupt"). The double clap stays off while IRIS speaks (its own voice could trigger it).
Talking over IRIS needs echo cancellation: part of the wake-word plan.

### Early speech (2026-12-23)

IRIS speaks the first checked sentence of an answer before the rest is written, only when that
model call offered no tools (text written before a tool call is never spoken) and the claim guard
passed the sentence. If the final reply differs from what was said, IRIS says "Correction." and the
full reply. Space or Escape cancels queued speech. `IRIS_EARLY_SPEECH=off` turns it off.

Every desktop chat call offers tools, so plain chat never qualified (8 questions: 2.05 s median both
ways). One-part calendar/tasks/weather questions are now answered from IRIS's own read without tools
(multi-part ones, matched by `MULTI_PART` in the engine, keep read-only tools to chain lookups).
Live, 9 calendar questions, free model: first sentence ready 1.34 s median vs full reply 2.29 s
(~0.95 s sooner to first sound). Automated only; not yet heard in the running app.