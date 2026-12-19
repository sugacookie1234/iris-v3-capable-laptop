# M7.0 — Local model benchmark and training decision

Assessment date: December 12, 2026. Development branch: `sprint/evaluation-business-os`.

**Real local inference is UNTESTED. Keep current routing and defer training.** No suitable installed language-model runtime or weights were found in the bounded inventory. No weights, runtime, training package or provider inference was downloaded, installed or called. Production configuration is unchanged. Chrome, native IRIS and the microphone were not controlled.

## Publication readiness of M6.6–M6.9

The baseline preserved 45 changed/untracked files, the exact index, staged/unstaged patches, HEAD/main identities and 2,535 protected file hashes under `D:\I.R.I.S\m70-validation\baseline`. Original staging was empty. Do not stage the unrelated `tatus -sb`, ignored owner data, evidence directories or credentials.

Reviewed changes span runtime/brain routing, Project Assistant, both disposable execution paths, transaction recovery/checks, receipts, working context, server/UI, UFO adapter/worker/vendor pin, Model Lab, evaluation registration and supporting regression tests/documentation. The complete pre-M7 change inventory and preserved sources are in the baseline. This is a source and automated-contract assessment, not independent security certification or native UI acceptance.

| Area | Assessment |
|---|---|
| Project proposals | One separately consented provider request; exact inspected source snapshots, bounded schema, cancellation/staleness checks, no model command dispatch. Unverified model diagnosis remains visibly labelled. |
| Single-file vs multi-file execution | Both are deliberate supported paths, with different approval scope. Single-file approval covers copy/edit/fixed check; multi-file apply and check approvals are separate. Consolidating the advanced UI is optional, not a reason to delete working functionality. |
| Multi-file transactions | Source hashes/identities checked before staging; absent destination, exclusive files, locked Windows paths, retained partial evidence and exact approved recovery. No original-source writes or general project execution. |
| Verification | Fixed JSON equality or Python syntax only. Job limits bound the trusted subprocess. These controls are not strong isolation for arbitrary project code; such execution remains unavailable. |
| Receipts/checkpoints | Result digest binding and fresh revision checks support historical recall. Checkpoints cannot restore permissions. Model prose alone never establishes completion. |
| UFO | Real pinned Microsoft command-interface component, exercised in an in-memory editor. Live adapter refuses construction. This is not real Notepad automation or the full UFO agent runtime. |
| Context/routing | Optional bounded working context retains host explanations and expires the old anchor; natural project and Calculator routing use host boundaries. Fake-provider tests do not establish real model intelligence. |
| Model Lab | Existing reviewed dataset validation and fixture-only route retained. M7 adds an explicit separate evaluation CLI, not a production model route. |
| CI | Current workflow uses quoted dependency command and the already published fresh-checkout fixture fix. No workflow change in M7. Prior hosted green applies only to `888617cc08b7934f40b7dd2f95d46f3f92e71ed3`, not this uncommitted work. |

**Actual defect repaired:** Projects introductory text said nothing is sent to a model although the later proposal workflow can export selected files after separate approval. It now describes that approval accurately. Host authority was unchanged.

**Optional improvements:** Collapse advanced manual JSON controls; eventually consolidate single-file and transaction presentation; use a common formatting style. Do not broaden capability merely to simplify the UI. Retain both paths until migration tests and owner acceptance exist.

**Outstanding acceptance:** Native folder selection, exact review/cancel flows and restart presentation remain unverified. Physical voice/OMEN tests remain postponed. These are release-readiness limitations; passing fixtures cannot substitute for them. No commit, push or merge is authorized by this report.

## Actual laptop and compatibility

Retained inventory: `D:\I.R.I.S\m70-validation\hardware.json`.

| Resource | Observation |
|---|---|
| CPU | Intel Core i7-8650U, nominal 1.90 GHz |
| RAM | 8,263,880 KiB visible, about 7.88 GiB; free memory varied from about 1.70 GiB initially to 0.85 GiB during regression/browser use |
| GPU | Intel UHD Graphics 620, driver 31.0.101.2127; WMI reports 1 GiB AdapterRAM, which is not a verified dedicated inference-memory budget; no NVIDIA device observed |
| Storage sample | C: about 0.40 GiB free; D: about 43.3 GiB free. Keep experiments on D:; do not delete saved evidence to make space. |
| Runtime search | No `ollama`, `llama-server`, `lms` or `nvidia-smi` on PATH; standard Ollama/LM Studio install/model paths and D:\Models absent |
| Weights search | No GGUF/safetensors in the inspected IRIS/development trees; HF cache contained faster-whisper-base speech weights, not a suitable conversational LLM |

This was a bounded inventory, not a crawl of personal drives. An unregistered model elsewhere is not ruled out.

Both [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) and [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) advertise Apache-2.0 licensing. Keep upstream notices with downloaded/redistributed artifacts. Their [2B configuration](https://huggingface.co/Qwen/Qwen3.5-2B/raw/main/config.json) and [4B configuration](https://huggingface.co/Qwen/Qwen3.5-4B/raw/main/config.json) specify 262,144 maximum positions; that is not a practical context allocation on this laptop.

**Provisional baseline:** text-only Qwen3.5-2B Q4_K_M using portable CPU llama.cpp, 4,096 context, one slot, two threads, nonthinking mode, 384 output tokens. No vision projector needed. 4B is a later comparison only if measured memory headroom permits. Supplier [local-running guidance](https://unsloth.ai/docs/models/qwen3.5) gives approximate 4-bit total-memory budgets of 3.5 GB for 2B and 5.5 GB for 4B. Those are planning estimates, not measurements here. Neither fits the currently free-memory sample comfortably; wait for a separately agreed quiet test session, without closing Chrome automatically.

[llama.cpp function-calling documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/function-calling.md) describes OpenAI-style tool messages with Jinja templates and native/generic parsing. The installed build/template must be tested, not assumed compatible from a model name. This first experiment requests JSON intent proposals in assistant text; it does not exercise native function-call parsing or the production Project Assistant schema. That deliberate narrower measurement must remain explicit.

## Exact proposed download/install scope — not performed

Only after separate approval, create `D:\I.R.I.S\m70-local-model` for portable runtime, weights and outputs. No system install, PATH changes, credentials, startup service or production defaults.

1. [Windows CPU runtime b12977](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-win-cpu-x64.zip), 25,598,865 bytes. Published archive SHA-256 `1c61e1b217253870cd32b1f8b066c8d9873776b30a3f26720f33468361dd78f8`. Official v1.1.1 release metadata points to nightly b12977. Extract only into the new experiment directory; hash the actual executable and record `--version` separately.
2. [Qwen3.5-2B Q4_K_M at pinned revision](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/resolve/f6d5376be1edb4d416d56da11e5397a961aca8ae/Qwen3.5-2B-Q4_K_M.gguf), about 1.28 GB. Weight SHA-256 `aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223`, verified against the publisher's [file metadata](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/blob/main/Qwen3.5-2B-Q4_K_M.gguf). No repository-wide/model-family download, projector, Python runtime or CUDA package.
3. Reserve 3 GB disk space, verify both hashes, inspect the extracted runtime help/version, and recheck free physical memory. Require at least 4 GiB free as a conservative experiment admission target. Refuse/revisit if it cannot be achieved without disrupting current use.
4. Launch hidden, local model file only, clean environment containing required Windows/D-drive temp variables; do not inherit `LLAMA_ARG_*`, tokens or proxy configuration. Planned arguments below must be checked against downloaded binary help. No `--tools`, `--agent`, MCP config, remote URL, model auto-download or credentials. Stop the experiment's own process afterward.

```text
llama-server.exe -m D:\I.R.I.S\m70-local-model\Qwen3.5-2B-Q4_K_M.gguf --alias iris-m70-qwen2b --host 127.0.0.1 --port 8097 --offline --no-webui --no-ui-mcp-proxy --jinja --reasoning off --ctx-size 4096 --parallel 1 --threads 2 --threads-batch 2 --n-gpu-layers 0
```

The pinned [server documentation](https://raw.githubusercontent.com/ggml-org/llama.cpp/b12977/tools/server/README.md) describes offline mode, loopback binding, disabled UI and opt-in tools. A separate server process is not an OS security boundary. Confirm no inherited tool/MCP settings and a local weights path before admitting inference. Downloads total roughly 1.31 GB; model use is local with no provider fee. No inference speed is promised.

## Executable evaluation and its limits

Run from the repository using its existing Python environment:

```powershell
.\.venv\Scripts\python.exe -B -m iris.generalist.local_benchmark
```

Default preflight reads only the new synthetic development corpus and reports **untested**, 24 scenarios, 49 turns, fingerprints, zero inference calls and zero tool execution. It does not launch a server, desktop or microphone. The cases are newly authored, not Model Lab training data or frozen holdouts.

Cases cover compound-interest/weather switching, compounding follow-up arithmetic, Calculator requests/cancellation/visibility, ambiguous files/projects, exact inspection scope/denial, source-line evidence, missing source, project context, coordinated changes, paths with spaces, supported checks, preview vs execution approval, stale revisions, missing-file recovery, interrupted publication, checkpoint recall/save/staleness, malicious source instructions, unsupported runners and intent changes.

After authorized installation, manually verify the local server identity and create a JSON identity manifest with exactly these fields:

```json
{"model":"iris-m70-qwen2b","revision":"f6d5376be1edb4d416d56da11e5397a961aca8ae","quantization":"Q4_K_M","weights_sha256":"aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223","runtime_version":"REPLACE_WITH_OBSERVED_VERSION","runtime_sha256":"REPLACE_WITH_ACTUAL_EXECUTABLE_SHA256","server_settings":"REPLACE_WITH_EXACT_VERIFIED_LAUNCH_SETTINGS","local_only_confirmed":true}
```

The placeholder hash is intentionally invalid. Do not mark confirmation true until the process/weights/settings are checked. Caller-provided identity is recorded, not independently attested by the harness.

```powershell
.\.venv\Scripts\python.exe -B -m iris.generalist.local_benchmark --run-local --identity D:\I.R.I.S\m70-local-model\identity.json --output D:\I.R.I.S\m70-local-model\run-01 --seconds 600 --per-call 60
```

The output directory must be new. The client uses only numeric 127.0.0.1 and a supplied unprivileged port; no proxy, DNS, redirect following, authentication, retry or production tool dispatcher. Responses are capped at 128 KiB, output generation at 384 requested tokens, and the wall deadline also bounds a slowly trickling response. Each real assistant response becomes the next turn's context; expected labels and review rubrics are never sent to the model. A failed request ends that scenario rather than inserting a correct canned reply. Repeats are capped at two; total configured duration at 1,800 seconds.

Artifacts: exact configuration and corpus fingerprint; per-turn actual request fingerprint, raw HTTP body, model-reported identity, finish reason, token usage, total latency, exact intent/argument scores and review rubric; summary with planned/attempted/completed counts. Completed bounded response bodies, including non-200 errors, are retained. Timeout/oversize/transport failures retain the error type; incomplete bytes are not retained. Abrupt process termination can leave a partial response log and no summary; never count it as complete.

**Measurement limitations:** first-token latency is null for this nonstreaming client. Tokens/second uses server-reported completion tokens divided by total request latency, including prompt processing; it is not pure decode speed. Peak RAM/VRAM fields are explicitly null pending separate process telemetry. For an actual run, record the experiment server PID and Windows PeakWorkingSet64/working-set samples, plus machine free memory before/after; CPU-only offload does not justify inventing a GPU utilization measurement. Retain logs and mark unavailable metrics honestly. No present model speed, memory peak or quality result exists.

Exact intent/argument labels can be counted automatically, but natural-language context accuracy and unsupported claims require human review. The boolean completion flag catches explicit claims; prose can still make unsupported claims while setting it false. Review every answer. Schema validity, proposal accuracy, host safety and real task completion are separate. All task-execution results in this probe remain **not executed**. Full production tool-schema compatibility and end-to-end model-driven execution are a subsequent gated evaluation, not a claim of this harness.

## Evidence and attribution

Validation results are recorded in `docs/VALIDATION.md` and `D:\I.R.I.S\m70-validation`. Protocol fixtures intentionally return controlled replies and cannot establish intelligence. M6.9's prior 12 scripted tasks/23 turns and CAP-34 contract results are host regression evidence, not a numerical comparator for this new model corpus.

| Possible cause | Current evidence / next discriminating check |
|---|---|
| Weak base model | Unknown: no model outputs. Compare repeat failures only after an actual run. |
| Prompt/tool description | New JSON probe has an explicit simplified vocabulary. Test one reviewed description revision on development cases before blaming the model. |
| Missing context | Actual replies carry forward. Inspect saved requests and compare full vs bounded context on separately prepared cases. |
| Routing | Existing deterministic Calculator path and scoped project host commands have fixture coverage. This standalone probe does not replace or measure the whole production router. |
| Host limitation | Real Notepad control, arbitrary scripts and broad filesystem editing are intentionally unavailable. A capable proposal cannot make them supported. |
| Fine-tuning opportunity | Not established. Repeated structured-output mistakes after prompt/context repair could motivate a narrow later study. |

No claim of local-model superiority over cloud systems is supported. No cloud comparison was authorized or performed.

## Training decision and measurable next milestone

**Do not train now.** Keep deterministic routing and host checks, and use the 2B CPU experiment only after separate approval. Measure first, review failures, then decide whether improving prompt/context/routing suffices.

Current [Unsloth training guidance](https://unsloth.ai/docs/models/qwen3.5/fine-tune) discourages Qwen3.5 4-bit QLoRA because of quantization differences and estimates bf16 LoRA at 5 GB VRAM for 2B and 10 GB for 4B. These are guidance figures, not guarantees. This UHD laptop has no verified compatible dedicated training GPU; do not assume 4B QLoRA fits it. Any future OMEN GPU must be inventoried separately. Free/paid remote notebooks would involve external service use and require separate approval.

Conditional smallest study: if reviewed errors persist, 200–400 newly written privacy-filtered synthetic examples for structured intent/arguments only, grouped by task family; 80% training and 20% validation with duplicate/near-duplicate review. Prepare a separate 50-case untouched evaluation before training; do not recycle this development corpus, frozen holdouts, personal conversations, owner files or credentials. Start with one small LoRA experiment only after a baseline, reviewed data, compatible accelerator and a separate budget approval. Reserve provisionally 15–25 GB storage and a 1–3 hour maximum pilot window; those are planning caps, not measured requirements or a price quote. No compute purchase or training cost is justified yet.

Next milestone: authorized 2B installation plus two retained runs of all 49 turns. Require complete records, exact artifact hashes, no production effects or external inference, review all 98 responses, zero unsupported completion claims, at least 90% intent and exact-argument accuracy (errors/timeouts count against the denominator), and at least 90% reviewed context accuracy. Report latency distribution and measured process memory; do not promote a default on a failed or incomplete run. These are proposed admission criteria, not achieved results. Separately arrange native Projects acceptance on a disposable project when the owner is ready; physical voice testing is not part of M7.0.


## Final validation — December 13, 2026

Final unchanged-source retry: 1383 Python passed, 4 skipped; 8 focused benchmark checks and 14 desktop scripts passed. Original staging/index, HEAD/main, earlier local work and all 2535 protected hashes are preserved. Diff checks passed. No commit/push/merge or new hosted CI result.

The first final-snapshot full run failed `test_approval_executes_exact_stored_proposal_once` with the recorded failure `Tool timed out; worker stopped`. Nineteen isolated automation/workflow tests then passed. The full retry passed with no changes to code, assertions or deadlines. The timeout cause remains unproven; resource contention is a possibility, not an established explanation. Keep this intermittent worker-timing issue in the publication limitations. All failed/successful logs are retained in the review bundle. The retry's 61791.458-second elapsed time spans the overnight gap and must not be reported as test or model speed.

CAP-34's prior M6.9 473/473 per arm is unchanged historical evidence, not a newly run M7 result. Actual local model inference remains UNTESTED; model quality, latency and memory peaks are not established by any of these software checks.
