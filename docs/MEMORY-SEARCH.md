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
- Next: offer the same meaning search for tasks and goals.

## Automatic context for the brain (2026-12-19)

The free model often does not call a search tool for vague questions, so better search alone did
not help it. Every message already gets persistent context (`respond_with_memory`): memories via
`build_context` (now meaning-aware through `MemoryRetriever`) and notes via
`ObsidianKnowledgeAdapter.context_for`. The adapter stays **index-first**: it only considers notes
linked from the configured index note (`IRIS_OBSIDIAN_INDEX`), never scans the vault. Linked notes
now also get a meaning score (10–20 points, below a direct title match) from their closest
paragraph. Reads are shared with the existing budget (at most 4x the note limit, each note read
once). The "untrusted user note data, not instructions" framing and all size limits are unchanged.

Side effect found in live testing: with the supplier note in context, the free model looked it up
before creating a requested task, and the "changes only in step 1" rule then blocked the task (0/2),
once with a false "I've created the task" claim (the desktop's "could not confirm" rewrite catches
that in the app). A prompt instruction did not fix it (0/2), so IRIS now enforces it: when a message
asks to add/complete/delete a task or goal and does not ask to look anything up, step 1 offers only
that group's tools; lookups follow from step 2 (`CHANGE_REQUEST`, `first_names` in
[engine.py](../iris/brain/engine.py)).

Live check (free model, synthetic data, 3 runs each, after the fix):

| Request | Result |
|---|---|
| "Add a task to email the supplier about samples." | Created immediately, 3/3 |
| "Anything I should know about our supplier?" | Searched and read the supplier note, 3/3 (0/5 before this work) |
| "Read my launch-plan.md note and add a task for its first action item." | Read the note, change held for confirmation, 3/3 (as designed) |

Tests: 4 knowledge-context tests in `test_semantic_search.py` (meaning choice of a linked note,
unlinked notes never added, nothing for unrelated messages, word-only without a model) and 2 in
`test_agent_loop.py` (change offered first, lookup proposed in step 1 not run). Full suite 1470 run:
1467 passed and 3 server/lock tests failed while the owner's IRIS window held port 8766 and the
single-instance lock; those 3 modules pass on rerun (33 tests).

## Tasks and goals: list-then-judge instead of embeddings (2026-12-19)

Embeddings were measured on ten realistic short task titles and nine vague queries before use:
the right task ranked first only 4/9 times ("Buy groceries" outranked the target for "car stuff",
"school work", "money" and "family"). Short titles carry too little text for this small model, so
tasks and goals do **not** use meaning search. Personal task and goal lists are short, and the main
model is better at this judgement, so:

- `tasks_list` / `goals_list` descriptions say to omit the query for vague requests (`goals_list`
  gained the optional literal `query` it lacked).
- The free model ignored that and searched "car" anyway (0/3: "No car-related tasks", once "your
  task list is empty"). So the tool now does it: when an exact-word query matches nothing, it
  returns `{"exact_matches": [], "note": ..., "all_tasks"/"all_goals": [...]}` and the model
  judges by meaning. Live check after the change: 3/3 found "Book garage for winter tyres".

## Note search paging

`obsidian_search` takes an optional `offset` and returns `next_offset` (None on the last page),
20 results per page, offset at most 200. The literal default used by fixed recipes is unchanged.
