# Meaning-based memory and note search (Phase 1)

Author: Claude (see [AUTHORSHIP.md](AUTHORSHIP.md)). 2026-12-19.

## What changed

Before, memory recall and Obsidian note search matched words only: "vehicle" could not find a note
about a "car", and a whole question such as "anything I should know about our supplier?" had to
appear literally in a note. Now both also match by meaning, using a small local embedding model.

| Part | File |
|---|---|
| Local embedder (all-MiniLM-L6-v2 ONNX on CPU, mean pooling, unit vectors) and a SQLite vector cache keyed by text hash | [iris/memory/embeddings.py](../iris/memory/embeddings.py) |
| Memory recall: meaning matches join the word (FTS) shortlist; similarity adds to the ranking score | [iris/memory/retrieval.py](../iris/memory/retrieval.py) |
| Note search: `search_notes(..., meaning=True)` appends notes whose closest ~800-character paragraph is similar, after word matches; results say `"match": "words"` or `"meaning"` with a similarity | [iris/obsidian.py](../iris/obsidian.py) |

Only the conversational `obsidian_search` tool (IRIS app and the Claude Code MCP server) opts in.
Fixed recipes such as the notes briefing keep the literal contract and unchanged result shape.

## Model

`sentence-transformers/all-MiniLM-L6-v2`, Apache-2.0, pinned revision `1110a243`, files
`onnx/model.onnx` (90,405,214 bytes) and `tokenizer.json` (466,247 bytes), downloaded once with the
owner's approval on 2026-12-19 to `.local/models/all-MiniLM-L6-v2` (git-ignored). It runs offline on
the existing `onnxruntime` and `tokenizers` packages; no new dependency, no upload, no cost. Load is
about 1.4 s; embedding is about 4 ms per text on the Dell. Without the model (fresh checkout, CI),
`get_embedder()` returns None and search is exactly the previous word search.

Note vectors are cached in `.local/note_embeddings.sqlite3` when IRIS's own launchers run
(`IRIS_EMBEDDING_CACHE`, set by `persistent_caches()` in real launches only, so tests never write there); other callers use an in-memory cache. Memory
vectors live in the memory database's `text_embeddings` table. Changed text is re-embedded.

## Thresholds (calibrated on sentence-length text)

Related pairs scored 0.35–0.50 (supplier question → supplier note 0.41, "vehicle maintenance" → car
note 0.40, "what drink do I like" → coffee preference 0.38, "my investments" → TFSA holdings 0.35);
unrelated pairs at most 0.22. Both thresholds are 0.33. Very short fragments are less reliable
(two four-word phrases scored 0.30 vs 0.32 the wrong way round), so meaning matches are ranked after
word matches and carry their similarity so the model can weigh them.

## Verification

`tests/test_semantic_search.py`: fake-embedder tests for memory and notes (meaning without shared
words, nothing for unrelated queries, caching, unchanged behaviour without the model, literal result
shape preserved, nothing written to disk without a cache setting) plus one real-model test that is
skipped when the model is absent.

## Limitations and next work

- English-tuned small model; a larger or multilingual model would need another approved download.
- Note search still scans up to `MAX_SCAN_NOTES` files per query; fine for the current vault.
- Next: offer the same meaning search for tasks/goals, and use it to pick context for the brain.
