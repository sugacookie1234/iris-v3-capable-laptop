"""Local wake word ("Hey Jarvis") with openWakeWord's published ONNX models on onnxruntime.

Three small models from openWakeWord v0.5.1 (Apache-2.0), kept in `.local/wakeword/`:
melspectrogram -> 32-band frames; embedding_model -> one 96-value vector per 80 ms from the last
76 frames; hey_jarvis -> a score from the last 16 vectors. Audio stays in memory (about one
second) and is never saved or sent; only "fired" leaves this module. Runs in its own thread so
the microphone callback never waits on a model.
"""
from __future__ import annotations

from collections import deque
from pathlib import Path
import queue
import threading
from typing import Any

RATE = 16000
CHUNK = 1280            # 80 ms at 16 kHz
WINDOW = 16000          # one second of audio for the mel frames
MEL_FRAMES = 76
EMBEDDINGS = 16
MODEL_FILES = ("melspectrogram.onnx", "embedding_model.onnx", "hey_jarvis_v0.1.onnx")
# SHA-256 of the files downloaded on 2026-12-24 with the owner's approval (GitHub release v0.5.1).
MODEL_SHA256 = {
    "melspectrogram.onnx": "ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f",
    "embedding_model.onnx": "70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f",
    "hey_jarvis_v0.1.onnx": "94a13cfe60075b132f6a472e7e462e8123ee70861bc3fb58434a73712ee0d2cb",
}


def model_dir(data_dir: str | Path) -> Path:
    return Path(data_dir) / "wakeword"


def available(data_dir: str | Path) -> bool:
    """All three files present with the expected contents."""
    import hashlib
    folder = model_dir(data_dir)
    try:
        return all(hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
                   for name, digest in MODEL_SHA256.items())
    except OSError:
        return False


def enabled(environment, data_dir) -> bool:
    """On when the verified models are present, unless IRIS_WAKE_WORD=off."""
    setting = str(environment.get("IRIS_WAKE_WORD", "on")).strip().lower()
    return setting not in ("off", "false", "0", "no") and available(data_dir)


class Scorer:
    """Stateful scoring of 16 kHz audio; `sessions` lets tests replace the three models."""

    def __init__(self, folder: Path | None = None, sessions: tuple[Any, Any, Any] | None = None):
        import numpy as np
        self._np = np
        if sessions is None:
            import onnxruntime as ort
            options = ort.SessionOptions()
            options.intra_op_num_threads = 1
            options.inter_op_num_threads = 1
            sessions = tuple(ort.InferenceSession(str(Path(folder) / name), options,
                                                  providers=["CPUExecutionProvider"]) for name in MODEL_FILES)
        self._mel, self._embed, self._wake = sessions
        self._audio = np.zeros(0, dtype=np.float32)
        self._pending = np.zeros(0, dtype=np.float32)
        self._embeddings: deque = deque(maxlen=EMBEDDINGS)

    def reset(self) -> None:
        np = self._np
        self._audio = np.zeros(0, dtype=np.float32)
        self._pending = np.zeros(0, dtype=np.float32)
        self._embeddings.clear()

    def feed(self, samples) -> float:
        """Add 16 kHz samples in -1..1; returns the highest score of the chunks completed."""
        np = self._np
        self._pending = np.concatenate([self._pending, np.asarray(samples, dtype=np.float32).ravel()])
        best = 0.0
        while self._pending.size >= CHUNK:
            chunk, self._pending = self._pending[:CHUNK], self._pending[CHUNK:]
            self._audio = np.concatenate([self._audio, chunk])[-WINDOW:]
            best = max(best, self._step())
        return best

    def _step(self) -> float:
        np = self._np
        if self._audio.size < WINDOW // 2:
            return 0.0
        pcm = (np.clip(self._audio, -1, 1) * 32767).astype(np.float32)[None, :]  # int16 scale
        mel = np.asarray(self._mel.run(None, {self._mel.get_inputs()[0].name: pcm})[0]).squeeze()
        mel = mel / 10 + 2
        if mel.ndim != 2 or mel.shape[0] < MEL_FRAMES:
            return 0.0
        window = mel[-MEL_FRAMES:].astype(np.float32)[None, :, :, None]
        vector = np.asarray(self._embed.run(None, {self._embed.get_inputs()[0].name: window})[0]).ravel()
        self._embeddings.append(vector.astype(np.float32))
        if len(self._embeddings) < EMBEDDINGS:
            return 0.0
        batch = np.stack(list(self._embeddings))[None, :, :]
        return float(np.asarray(self._wake.run(None, {self._wake.get_inputs()[0].name: batch})[0]).ravel()[0])


def resample(block, rate: int):
    """Mono float block at `rate` to 16 kHz (linear; enough for a wake score)."""
    import numpy as np
    data = np.asarray(block, dtype=np.float32)
    if data.ndim > 1:
        data = data.mean(axis=1)
    if rate == RATE or data.size == 0:
        return data
    count = int(round(data.size * RATE / rate))
    return np.interp(np.linspace(0, data.size - 1, count), np.arange(data.size), data).astype(np.float32)


class WakeWordListener:
    """Takes microphone blocks without blocking; `pop_fired()` is True once per detection."""

    def __init__(self, scorer: Scorer, rate: int, threshold: float = 0.5):
        self._scorer = scorer
        self._rate = rate
        self.threshold = threshold
        self._blocks: queue.Queue = queue.Queue(maxsize=25)  # about one second at 40 ms
        self._fired = threading.Event()
        self._paused = threading.Event()
        self._closed = threading.Event()
        self._thread = threading.Thread(target=self._run, name="iris-wake-word", daemon=True)
        self._thread.start()

    def feed(self, block) -> None:
        if self._paused.is_set() or self._closed.is_set():
            return
        try:
            self._blocks.put_nowait(block.copy() if hasattr(block, "copy") else block)
        except queue.Full:
            pass  # a slow model skips audio; it never stalls the microphone

    def pause(self, paused: bool) -> None:
        """While IRIS is busy or speaking: no audio is scored, so its own voice cannot wake it."""
        if paused and not self._paused.is_set():
            self._paused.set()
            self._fired.clear()  # a detection from just before IRIS got busy must not fire later
            self._drain()
            self._reset = True
        elif not paused:
            self._paused.clear()

    def pop_fired(self) -> bool:
        if self._fired.is_set():
            self._fired.clear()
            return True
        return False

    def close(self) -> None:
        self._closed.set()
        self._thread.join(timeout=1)

    _reset = False

    def _drain(self):
        try:
            while True:
                self._blocks.get_nowait()
        except queue.Empty:
            pass

    def _run(self):
        while not self._closed.is_set():
            try:
                block = self._blocks.get(timeout=0.2)
            except queue.Empty:
                continue
            if self._reset:
                self._scorer.reset()
                self._reset = False
            try:
                if self._scorer.feed(resample(block, self._rate)) >= self.threshold:
                    self._fired.set()
                    self._scorer.reset()  # one detection per phrase
            except Exception:
                self._closed.set()  # a broken model turns the wake word off, never the clap
