# Phase 1: multi-step tool loop

Author: Claude (see [AUTHORSHIP.md](AUTHORSHIP.md)). Branch `phase1/agent-loop`.

## What changed

Before this change, IRIS could make one tool call per message, then had to answer. Now
`IRISBrain.respond` ([engine.py](../iris/brain/engine.py), `_run_tool_loop` / `_loop_call`) runs a
bounded loop: the model calls tools, sees the results and decides the next step, until it answers.

Example: "show my tasks about the launch and check my notes for it" can list tasks, then search notes
for what it found, then answer. Before, it stopped after the first lookup.

## Rules (owner-approved 2026-12-19)

| Rule | Where enforced |
|---|---|
| At most `MAX_TOOL_STEPS = 5` tool steps and `MAX_TOOL_CALLS = 8` calls per message. Hitting the limit gives one final answer without tools, ending with "I stopped after N tool steps". | `_run_tool_loop` |
| Read-only tools (no side effects, reversible) chain freely across steps. | `_loop_call` |
| Tools that change records (`side_effects` non-empty or not reversible) run **only in step 1**, before any tool output has been seen. Later attempts fail with `AUTHORITY_DENIED` and the model is told to ask the user to confirm in a new message. This stops text inside a note, file or calendar entry from triggering a change. | `_loop_call` |
| Every change asks the owner. Changes run with `explicitly_requested=False`, so the executor always requires approval, and the desktop routes them to `DesktopRuntime._ask_approval`, which ignores the automatic-organisation standing permission. Automatic organisation's own background actions keep that permission (unchanged). | `_loop_call`, `runtime.py` |
| An identical call (same tool and arguments) is not run twice; it ends the loop with a final no-tool answer. | `_loop_call` |
| Tool selection is still keyword-gated (`is_task_request`, `is_obsidian_request`, …); several groups can be active at once. Replacing this router is the next step. | unchanged |

`BrainResult.tool_results` now holds every step's result. `BrainResult.tool_result` is the first
failure, otherwise the last result, so the desktop's "I could not confirm that action completed"
safeguard and execution-evidence summary keep working.

Reply limits were raised: FAST 500 → 1,500 tokens, DEEP 1,600 → 4,000 (`_options_for`). The default
model stays the free OpenRouter model at the owner's request; no paid provider was enabled.

## Verification

- New: [tests/test_agent_loop.py](../tests/test_agent_loop.py), 7 tests using real task tools in a
  temporary database and a scripted fake model: read chaining, change blocked after a read,
  standing permission bypassed for conversational changes, approved change runs once, repeat stops the
  loop, step limit, too many calls at once.
- Updated deliberately (old one-call or 500-token assumptions): `test_brain_engine`,
  `test_provider_timing`, `test_openai_compatible`, `test_workspace_tool` (2 assertions).
- Full suite: see the tracker entry for the exact count.
- Not verified: behaviour with a real model. Free models may plan tool steps poorly; that is a model
  quality question for the live check below, not something these tests measure.

## Limitations and next work

1. Live check with the configured free model on a few multi-step requests (needs the owner's go-ahead).
2. Replace keyword tool gating with model-chosen tools from the full registry (Phase 1, step 2).
3. Meaning-based memory search alongside the existing word search (Phase 1, step 4).
