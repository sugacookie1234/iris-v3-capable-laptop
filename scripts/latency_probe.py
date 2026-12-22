"""Time-to-first-token and total time for IRIS's real requests, per model and setting.

Captures the exact request bodies IRIS sends for a few benchmark cases (synthetic data, see
model_benchmark.py), then replays them with streaming under each variant and reports medians.
Free models only.  Usage: .venv\\Scripts\\python.exe scripts\\latency_probe.py out.json [rounds]
"""
from __future__ import annotations

import json
from pathlib import Path
import statistics
import sys
import tempfile
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import model_benchmark  # noqa: E402
from iris.brain.providers import openai_compatible  # noqa: E402
from iris.local_config import effective_environment  # noqa: E402

CASES = ["Good morning, IRIS.", "What's on my plate?",
         "I'm going to skip sleep tonight to finish my coding project.", "What day of the week is 25 December 2026?"]
SUPER, LIGHT = "nvidia/nemotron-3.5-super-vl:free", "nvidia/nemotron-3.5-lightning:free"
VARIANTS = {
    "lightning (current)": (LIGHT, {"reasoning": {"effort": "none"}}),
    "super, thinking on (as now)": (SUPER, {}),
    "super, thinking off": (SUPER, {"reasoning": {"effort": "none"}}),
    "super, thinking low": (SUPER, {"reasoning": {"effort": "low"}}),
    "super, off + fastest host": (SUPER, {"reasoning": {"effort": "none"}, "provider": {"sort": "latency"}}),
}


def capture() -> list[dict]:
    bodies, real = [], openai_compatible.urlopen

    def recording(request, timeout=None):
        if request.full_url.endswith("/chat/completions"):
            bodies.append(json.loads(request.data))
        return real(request, timeout=timeout)

    openai_compatible.urlopen = recording
    brain = model_benchmark.build(Path(tempfile.mkdtemp(prefix="iris-lat-")), LIGHT)
    from iris.memory.integration import respond_with_memory
    from iris.memory.store import MemoryStore
    first = []
    for text in CASES:
        bodies.clear()
        with MemoryStore(Path(tempfile.mkdtemp()) / "m.sqlite3") as store:
            respond_with_memory(brain, text, memory_store=store)
        first.append(bodies[0])  # the first model call: what the owner waits on before any words
        time.sleep(2)
    openai_compatible.urlopen = real
    return first


def stream(body: dict, key: str) -> tuple[float | None, float, int]:
    payload = dict(body, stream=True)
    request = Request("https://openrouter.ai/api/v1/chat/completions", json.dumps(payload).encode(),
                      {"Authorization": "Bearer " + key, "Content-Type": "application/json"}, method="POST")
    started, first = time.monotonic(), None
    chunks = 0
    with urlopen(request, timeout=90) as response:
        for line in response:
            if not line.startswith(b"data: ") or line.strip() == b"data: [DONE]":
                continue
            delta = (json.loads(line[6:]).get("choices") or [{}])[0].get("delta", {})
            if (delta.get("content") or delta.get("tool_calls")) and first is None:
                first = time.monotonic() - started
            chunks += 1
    return first, time.monotonic() - started, chunks


def main():
    out = Path(sys.argv[1])
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    key = effective_environment()["IRIS_API_KEY"]
    bodies = capture()
    sizes = [len(json.dumps(b)) for b in bodies]
    print(f"captured {len(bodies)} first requests; request size {min(sizes)}-{max(sizes)} characters "
          f"(~{max(sizes) // 4} tokens); tools offered: {[len(b.get('tools', [])) for b in bodies]}")
    report = {"request_chars": sizes, "variants": {}}
    for name, (model, extra) in VARIANTS.items():
        firsts, totals, errors = [], [], 0
        for _ in range(rounds):
            for body in bodies:
                variant = {k: v for k, v in body.items() if k not in ("reasoning", "provider")}
                variant.update(model=model, **extra)
                try:
                    first, total, _ = stream(variant, key)
                    totals.append(total)
                    if first is not None:
                        firsts.append(first)
                except Exception as exc:  # rate limits
                    errors += 1
                    print("   ", name, type(exc).__name__, str(exc)[:80])
                time.sleep(2)
        row = {"first_word_median_s": round(statistics.median(firsts), 2) if firsts else None,
               "total_median_s": round(statistics.median(totals), 2) if totals else None,
               "samples": len(totals), "errors": errors}
        report["variants"][name] = row
        print(f"  {name:30} first words {row['first_word_median_s']}s  total {row['total_median_s']}s  "
              f"(n={row['samples']}, errors {errors})", flush=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
