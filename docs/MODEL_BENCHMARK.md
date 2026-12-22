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
