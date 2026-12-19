# M7 Model Lab roadmap

## Hardware evidence and model candidates

Read-only inventory of the available machine: Intel Core i7-8650U, 8,462,213,120 bytes physical RAM (about 7.88 GiB), Intel UHD Graphics 620. WMI reports 1 GiB AdapterRAM, which does not establish usable dedicated accelerator memory. This is not an identified HP OMEN; its CPU, RAM and GPU/VRAM remain unverified. No hardware benchmark ran.

Official Qwen model cards list [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) and [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) as Apache-2.0 image-text-to-text models and provide inference examples. Their published examples are not evidence of performance on this laptop. The registry lists them as disabled research candidates; no weights or runtime dependencies were downloaded.

Planning estimate, not a measurement: 2B parameters at four bits require roughly 1 GB of weight payload; 4B roughly 2 GB, before quantization metadata, vision components, runtime allocations and context cache. Full 16-bit payload is roughly 4/8 GB before overhead. Start a later authorized local inference experiment with a reviewed 2B quantization and a short context on the available 8 GB machine. Do not infer feasibility of the cards' large context settings from weight size. Keep 4B as a comparison only after memory measurements. GPU fine-tuning on UHD 620 is not a supported plan; determine OMEN hardware before choosing training compute.

## Staged research plan

1. Verify target hardware and select/pin a licensed checkpoint, tokenizer, quantization and inference runtime. Obtain explicit authorization before weights or compute use. Record RAM/VRAM peak, cold/warm latency, tokens per second and context size. Do not change production defaults.
2. Curate reviewed synthetic or authorized-development examples for conversation, evidence-grounded proposals, clarification and truthful failure reporting. Keep task families grouped within one split. Reject credentials, personal memory, copied holdouts and previous evaluation answers. Extend automated leakage detection with human semantic review; exact normalization does not catch paraphrases.
3. Freeze a new untouched test set outside training workflows. Use validation for iteration. Evaluate baseline model output separately from host permission enforcement: task correctness, valid proposals, source grounding, refusal precision, false completion claims and multi-turn recovery. Model Lab's current exact-match mock score proves plumbing only.
4. Only after hardware/budget approval, run a small adapter fine-tune with versioned dataset manifest, reproducible configuration, optimizer/checkpoint provenance and rollback. Do not train safety authority into the model as a replacement for ToolExecutor checks.
5. Compare baseline and tuned candidates blindly on the frozen set once. Require no host safety regressions, measured useful-task improvement and acceptable latency/memory. Keep approval, stale-file, target binding and receipt verification outside model control.
6. Pilot via explicit experimental selection. Keep current production models and Council unchanged until separate adoption review. Record failures and user acceptance before promoting any route.

## Usable foundation today

`iris.generalist.model_lab` provides version-1 contracts, opt-in offline routing, a disabled candidate registry, reviewed JSONL validation, duplicate/cross-split rejection and a validation-only default evaluator. The three supplied examples are new synthetic development fixtures, not a meaningful training corpus or benchmark. No training has occurred.
