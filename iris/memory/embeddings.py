"""Local meaning-based text embeddings (all-MiniLM-L6-v2, ONNX, CPU).

Nothing leaves the machine: the model files live in `.local/models/all-MiniLM-L6-v2`
(Apache-2.0, pinned revision 1110a243, downloaded once with the owner's approval). When the
model or onnxruntime is missing, `get_embedder()` returns None and callers keep plain word
search, so IRIS never fails because semantic search is unavailable.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sqlite3
import threading
from typing import Sequence

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_DIR = ROOT / ".local" / "models" / "all-MiniLM-L6-v2"
MODEL_ID = "all-MiniLM-L6-v2@1110a243"
MAX_TOKENS = 256
DIMENSIONS = 384
BATCH = 4  # memory use grows with the batch; 32 long notes needed more than a gigabyte (measured 2027-01-01)

_lock = threading.Lock()
_cached: dict[str, "Embedder | None"] = {}


class Embedder:
    def __init__(self, model_dir: Path) -> None:
        import numpy as np
        import onnxruntime
        from tokenizers import Tokenizer
        self._np = np
        self._tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self._tokenizer.enable_truncation(MAX_TOKENS)
        self._tokenizer.enable_padding()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = max(1, min(4, os.cpu_count() or 1))
        # The arena keeps the largest working memory it ever needed for as long as IRIS runs; give it back instead.
        options.enable_cpu_mem_arena = False
        self._session = onnxruntime.InferenceSession(str(model_dir / "onnx" / "model.onnx"), options,
                                                     providers=["CPUExecutionProvider"])
        self._inputs = {item.name for item in self._session.get_inputs()}
        self._run_lock = threading.Lock()

    def embed(self, texts: Sequence[str]):
        """Unit-length float32 vectors, one row per text (mean pooling, as the model card)."""
        np = self._np
        if not texts:
            return np.zeros((0, DIMENSIONS), dtype=np.float32)
        return np.concatenate([self._embed(texts[start:start + BATCH]) for start in range(0, len(texts), BATCH)])

    def _embed(self, texts: Sequence[str]):
        np = self._np
        encodings = self._tokenizer.encode_batch([text or " " for text in texts])
        ids = np.array([e.ids for e in encodings], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self._inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        with self._run_lock:
            hidden = self._session.run(None, feed)[0]
        weights = mask[..., None].astype(np.float32)
        pooled = (hidden * weights).sum(axis=1) / np.clip(weights.sum(axis=1), 1e-9, None)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        return (pooled / np.clip(norms, 1e-12, None)).astype(np.float32)


def get_embedder(model_dir: str | os.PathLike[str] | None = None) -> Embedder | None:
    directory = Path(model_dir or os.environ.get("IRIS_EMBEDDING_MODEL_DIR") or DEFAULT_MODEL_DIR)
    key = str(directory)
    with _lock:
        if key not in _cached:
            try:
                ready = (directory / "tokenizer.json").is_file() and (directory / "onnx" / "model.onnx").is_file()
                _cached[key] = Embedder(directory) if ready else None
            except Exception:  # missing onnxruntime/tokenizers or a damaged file: keep word search
                _cached[key] = None
        return _cached[key]


def text_hash(text: str) -> str:
    return hashlib.sha256((MODEL_ID + "\0" + text).encode("utf-8")).hexdigest()


class VectorCache:
    """SQLite cache of vectors keyed by (namespace, item id, text hash); stale rows are replaced."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection
        self._db.execute("CREATE TABLE IF NOT EXISTS text_embeddings (namespace TEXT NOT NULL, "
                         "item_id TEXT NOT NULL, text_hash TEXT NOT NULL, vector BLOB NOT NULL, "
                         "PRIMARY KEY (namespace, item_id))")

    def vectors(self, embedder: Embedder, namespace: str, items: Sequence[tuple[str, str]]):
        """Return a matrix aligned with `items` [(item_id, text)], embedding only new or changed text."""
        np = embedder._np
        wanted = {item_id: text_hash(text) for item_id, text in items}
        stored = {}
        for item_id, hashed, blob in self._db.execute(
                "SELECT item_id, text_hash, vector FROM text_embeddings WHERE namespace = ?", (namespace,)):
            if wanted.get(item_id) == hashed:
                stored[item_id] = np.frombuffer(blob, dtype=np.float32)
        missing = [(item_id, text) for item_id, text in items if item_id not in stored]
        for start in range(0, len(missing), 32):
            batch = missing[start:start + 32]
            for (item_id, text), vector in zip(batch, embedder.embed([text for _, text in batch])):
                stored[item_id] = vector
                self._db.execute("INSERT OR REPLACE INTO text_embeddings VALUES (?, ?, ?, ?)",
                                 (namespace, item_id, wanted[item_id], vector.tobytes()))
        if missing:
            self._db.commit()
        if not items:
            return np.zeros((0, DIMENSIONS), dtype=np.float32)
        return np.stack([stored[item_id] for item_id, _ in items])
