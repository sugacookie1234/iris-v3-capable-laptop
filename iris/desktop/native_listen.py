"""Record one spoken request with the local microphone, inside the IRIS process.

Used when the page cannot open the microphone itself (for example Claude Code's
built-in browser pane, which blocks capture). Endpointing is a direct port of
`SpeechEndpoint` in web/voice-input.js, so both paths stop at the same moments.
Audio stays in memory and is handed to the existing transcription pipeline only
when speech was heard; silence is discarded without any upload.
"""
from __future__ import annotations

import contextlib
import importlib
import io
import math
import queue
import threading
import time
from typing import Any, Callable
import wave

SAMPLE_RATE = 16_000
BLOCK_MS = 40
MAX_SECONDS = 30
STALL_SECONDS = 2.0  # no audio at all for this long means the device stopped
NATIVE_MIN_LEVEL = 0.004  # voice floor without browser auto gain; room noise x3 still applies
MAX_GAIN = 20.0
LEAD_IN_MS = 350  # clap tail/echo ignored at the start of hands-free listening


def _normalise(samples: list[float]) -> list[float]:
    """Raise quiet captures to a normal level (peak 0.9, at most 20x) before recognition."""
    peak = max((abs(value) for value in samples), default=0.0)
    if peak <= 0:
        return samples
    gain = min(MAX_GAIN, 0.9 / peak)
    return samples if gain <= 1 else [value * gain for value in samples]


class ListenBusy(RuntimeError):
    """Another native recording is already running."""


class SpeechEndpoint:
    """Energy-based endpointing; mirrors web/voice-input.js SpeechEndpoint (times in ms)."""

    def __init__(self, *, now: float = 0, initial_silence_ms: float = 6000, end_silence_ms: float = 1100,
                 min_speech_ms: float = 160, max_duration_ms: float = 30000,
                 min_level: float = 0.012, noise: float = 0.004, noise_ratio: float = 3.0) -> None:
        # Defaults match the browser, whose microphone has automatic gain. Native capture
        # is quieter: NativeListener passes a lower floor, starts the room-noise estimate low
        # so it learns the real level, and uses 2.5x noise. Otherwise speech blocks below the
        # starting threshold are counted as noise and keep raising it.
        self.min_level = min_level
        self.noise_ratio = noise_ratio
        self.started = self.last = self.last_speech = now
        self.initial_silence_ms = initial_silence_ms
        self.end_silence_ms = end_silence_ms
        self.min_speech_ms = min_speech_ms
        self.max_duration_ms = max_duration_ms
        self.noise = noise
        self.run = 0.0
        self.heard_speech = False

    def update(self, level: float, now: float) -> str | None:
        gap = now - self.last
        self.last = now
        continuous = math.isfinite(gap) and 0 <= gap <= 120
        elapsed = min(100, gap) if continuous else 0
        if not continuous:
            self.run = 0
        finite = math.isfinite(level)
        if finite and level > max(self.min_level, self.noise * self.noise_ratio):
            self.run += elapsed
            if self.run >= self.min_speech_ms:
                self.heard_speech = True
            self.last_speech = now
        else:
            self.run = 0
            if finite:
                self.noise = 0.98 * self.noise + 0.02 * max(0.0, level)
        if not self.heard_speech and now - self.started >= self.initial_silence_ms:
            return "quiet"
        if self.heard_speech and now - self.last_speech >= self.end_silence_ms:
            return "speech"
        if now - self.started >= self.max_duration_ms:
            return "speech" if self.heard_speech else "quiet"
        return None


def _wav(samples: list[float]) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(b"".join(
            int(max(-1.0, min(1.0, value)) * 32767).to_bytes(2, "little", signed=True) for value in samples))
    return buffer.getvalue()


def _device_index(audio: Any, name: str | None) -> int | None:
    """Match the clap listener's device by name; None means the system default."""
    wanted = " ".join(str(name or "").split()).casefold()
    if not wanted:
        return None
    for index, device in enumerate(audio.query_devices()):
        label = " ".join(str(device.get("name", "")).split()).casefold()
        if device.get("max_input_channels", 0) >= 1 and (label == wanted or label.startswith(wanted)):
            return index
    return None


class NativeListener:
    """One bounded recording at a time; stop() ends it early, cancel() discards it."""

    def __init__(self, *, audio_module: Any | None = None, clock: Callable[[], float] = time.monotonic,
                 standby: Any | None = None) -> None:
        # standby: the NativeClapListener. While it holds the microphone, a second stream can
        # fail (exclusive Windows inputs), so the spoken request borrows its open stream.
        self._standby = standby
        self._audio = audio_module
        self._clock = clock
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._cancel = threading.Event()
        self._busy = False
        self.last_capture: dict | None = None

    def stop(self) -> None:
        self._stop.set()

    def cancel(self) -> None:
        self._cancel.set()

    def listen(self, *, device: str | None = None, auto_stop: bool = True,
               initial_silence_ms: int = 6000, max_ms: int = MAX_SECONDS * 1000) -> tuple[str, bytes | None]:
        """Return ("speech", wav), ("quiet", None) or ("cancelled", None)."""
        with self._lock:
            if self._busy:
                raise ListenBusy("IRIS is already listening.")
            self._busy = True
            self._stop.clear()
            self._cancel.clear()
        try:
            return self._record(device, auto_stop, initial_silence_ms, max(1000, min(max_ms, MAX_SECONDS * 1000)))
        finally:
            with self._lock:
                self._busy = False

    def _record(self, device, auto_stop, initial_silence_ms, max_ms):
        audio = self._audio or importlib.import_module("sounddevice")
        blocks: queue.Queue = queue.Queue(maxsize=256)

        def receive(indata, _frames, _timing, _status):
            try:
                blocks.put_nowait([float(row[0]) if hasattr(row, "__len__") else float(row) for row in indata])
            except queue.Full:
                pass

        samples: list[float] = []
        audio_ms = 0.0  # time is measured in received audio, so endpointing matches what was heard
        last_audio = self._clock()
        endpoint = SpeechEndpoint(now=0, initial_silence_ms=initial_silence_ms, max_duration_ms=max_ms,
                                  min_level=NATIVE_MIN_LEVEL, noise=0.001, noise_ratio=2.5)
        release = None
        standby_device = self._standby.capturing() if self._standby is not None else None
        if standby_device is not None:
            try:
                release = self._standby.borrow_audio(lambda data: receive(data, None, None, None))
            except RuntimeError:
                release = None
        if release is not None:
            from iris.desktop.clap_listener import SAMPLE_RATE as STANDBY_RATE
            index, rate, stream = "standby", STANDBY_RATE, contextlib.nullcontext()
        else:
            index, rate, stream = _open_stream(audio, _device_index(audio, device), receive)
        try:
            with stream:
                while True:
                    if self._cancel.is_set():
                        return "cancelled", None
                    if self._stop.is_set() or audio_ms >= max_ms:
                        break
                    try:
                        block = blocks.get(timeout=BLOCK_MS / 1000 * 2)
                    except queue.Empty:
                        if self._clock() - last_audio > STALL_SECONDS:
                            raise OSError("The microphone stopped sending audio.")
                        continue
                    last_audio = self._clock()
                    audio_ms += len(block) * 1000 / rate
                    if auto_stop and audio_ms <= LEAD_IN_MS:
                        # Hands-free listening starts on the second clap: skip its tail and
                        # room echo so they are neither "speech" nor part of the request.
                        continue
                    samples.extend(block)
                    if auto_stop:
                        level = math.sqrt(sum(value * value for value in block) / len(block)) if block else 0.0
                        decision = endpoint.update(level, audio_ms)
                        if decision == "quiet":
                            return "quiet", None
                        if decision == "speech":
                            break
            if auto_stop and not endpoint.heard_speech:
                return "quiet", None
            if len(samples) < rate // 10:
                return "quiet", None
            return "speech", _wav(_normalise(_resample(samples, rate)))
        finally:
            if release is not None:
                release()
            # Content-free capture summary (numbers only) for diagnosing silent or wrong devices.
            try:
                if index == "standby":
                    name = "standby: " + str(standby_device)[:70]
                else:
                    info = audio.query_devices(index) if index is not None else audio.query_devices(kind="input")
                    name = " ".join(str(info.get("name", "")).split())[:80]
            except Exception:
                name = ""
            self.last_capture = {
                "device": index, "device_name": name, "requested": device, "rate": rate,
                "seconds": round(len(samples) / rate, 2),
                "peak": round(max((abs(value) for value in samples), default=0.0), 4),
                "rms": round(math.sqrt(sum(v * v for v in samples) / len(samples)), 4) if samples else 0.0,
                "dc": round(sum(samples) / len(samples), 4) if samples else 0.0,
                "heard_speech": endpoint.heard_speech,
            }


def _open_stream(audio: Any, index: int | None, receive):
    """Open the first input that works: matched device, then the shared system default.

    Some Windows host APIs refuse 16 kHz (WASAPI, WDM-KS), so each device is tried at 16 kHz and
    then at its own rate (converted later). WDM-KS entries are exclusive: when the clap listener
    already holds one, a second stream fails with "Invalid device", so the shared default
    microphone is the fallback.
    """
    candidates = [index] if index is None else [index, None]
    last_error: Exception | None = None
    for candidate in candidates:
        try:
            info = (audio.query_devices(candidate, "input") if candidate is not None
                    else audio.query_devices(kind="input"))
            native = int(info.get("default_samplerate") or 48000)
        except Exception:
            native = 48000
        for rate in dict.fromkeys((SAMPLE_RATE, native)):
            try:
                return candidate, rate, audio.InputStream(
                    device=candidate, samplerate=rate, channels=1, dtype="float32",
                    blocksize=rate * BLOCK_MS // 1000, callback=receive)
            except Exception as error:  # sounddevice.PortAudioError
                last_error = error
    raise last_error or OSError("No microphone could be opened.")


def _resample(samples: list[float], rate: int) -> list[float]:
    """Linear-interpolation conversion to 16 kHz (speech recognition input)."""
    if rate == SAMPLE_RATE:
        return samples
    step = rate / SAMPLE_RATE
    count = int(len(samples) / step)
    last = len(samples) - 1
    out = []
    for index in range(count):
        position = index * step
        low = int(position)
        high = min(low + 1, last)
        fraction = position - low
        out.append(samples[low] * (1 - fraction) + samples[high] * fraction)
    return out
