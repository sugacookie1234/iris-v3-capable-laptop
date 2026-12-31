"""Wake word: the listener hand-off with a fake detector, and the real models when present."""
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from iris.desktop import clap_listener as clap
from iris.voice import wake_word
from tests.test_desktop_clap_listener import Clock, FakeAudio, wait_for

ROOT = Path(__file__).resolve().parents[1]


class FakeWake:
    def __init__(self):
        self.fed, self.paused, self.closed = 0, [], False
        self._fired = threading.Event()

    def feed(self, _block):
        self.fed += 1

    def pause(self, paused):
        self.paused.append(paused)
        if paused:
            self._fired.clear()

    def hear(self):
        self._fired.set()

    def pop_fired(self):
        if self._fired.is_set():
            self._fired.clear()
            return True
        return False

    def close(self):
        self.closed = True


class ListenerHandOffTests(unittest.TestCase):
    def setUp(self):
        self.clock, self.audio, self.wake = Clock(), FakeAudio(), FakeWake()
        self.probe = patch.object(clap, "_probe_input_max_rms", return_value=0.002)
        self.probe.start()
        self.listener = clap.NativeClapListener(audio_backend=self.audio, environment={}, clock=self.clock,
                                                rms=float, wake_factory=lambda: self.wake)

    def tearDown(self):
        self.listener.close()
        self.probe.stop()

    def state(self, busy=False):
        return self.listener.update("window-a", busy)

    def block(self):
        self.clock.advance(0.04)
        self.audio.current.emit(0.001)
        time.sleep(0.01)

    def test_hey_jarvis_triggers_like_a_double_clap_and_audio_reaches_only_the_detector(self):
        self.state()
        wait_for(lambda: self.state()["active"])
        self.block()
        self.wake.hear()
        self.block()
        wait_for(lambda: self.state()["sequence"] == 1)
        self.assertGreater(self.wake.fed, 0)

    def test_no_wake_while_iris_is_busy_or_speaking(self):
        self.state()
        wait_for(lambda: self.state()["active"])
        self.state(True)          # IRIS busy or speaking
        self.block()
        self.wake.hear()          # e.g. IRIS saying "Jarvis" itself
        self.block()
        self.assertIn(True, self.wake.paused)
        self.state(False)
        self.block()
        self.assertEqual(self.state()["sequence"], 0)

    def test_closing_the_listener_closes_the_detector(self):
        self.state()
        wait_for(lambda: self.state()["active"])
        self.listener.close()
        wait_for(lambda: self.wake.closed)


class SwitchTests(unittest.TestCase):
    def test_off_without_verified_models_or_when_switched_off(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertFalse(wake_word.enabled({}, folder))
            (Path(folder) / "wakeword").mkdir()
            for name in wake_word.MODEL_FILES:
                (Path(folder) / "wakeword" / name).write_bytes(b"not the real model")
            self.assertFalse(wake_word.available(folder))  # wrong contents never load
        if wake_word.available(ROOT / ".local"):
            self.assertTrue(wake_word.enabled({}, ROOT / ".local"))
            self.assertFalse(wake_word.enabled({"IRIS_WAKE_WORD": "off"}, ROOT / ".local"))


@unittest.skipUnless(wake_word.available(ROOT / ".local"), "wake word models not downloaded")
class RealModelTests(unittest.TestCase):
    """Synthetic speech from Windows' offline voice; no microphone."""

    def score(self, phrase):
        import numpy as np
        import wave
        try:
            import win32com  # noqa: F401
        except ImportError:
            pass
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "phrase.wav"
            import subprocess
            script = ("Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                      "$f=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,"
                      "[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono);"
                      f"$s.SetOutputToWaveFile('{path}',$f); $s.Speak('{phrase}'); $s.Dispose()")
            done = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, timeout=60)
            if done.returncode or not path.exists():
                self.skipTest("Windows speech synthesis unavailable")
            with wave.open(str(path)) as clip:
                audio = np.frombuffer(clip.readframes(clip.getnframes()), np.int16).astype(np.float32) / 32768
        audio = np.concatenate([np.zeros(16000, np.float32), audio, np.zeros(16000, np.float32)])
        scorer = wake_word.Scorer(wake_word.model_dir(ROOT / ".local"))
        return max(scorer.feed(audio[i:i + 640]) for i in range(0, audio.size, 640))

    def test_the_phrase_wakes_and_other_speech_does_not(self):
        self.assertGreater(self.score("Hey Jarvis"), 0.5)
        self.assertLess(self.score("Hey there, what is the weather like today?"), 0.5)
        self.assertLess(self.score("Iris, open Moodle please"), 0.5)

    def test_resampling_from_the_microphone_rate(self):
        import numpy as np
        block = np.zeros((clap.BLOCK_SAMPLES, 1), np.float32)
        self.assertEqual(wake_word.resample(block, clap.SAMPLE_RATE).size, 640)


if __name__ == "__main__":
    unittest.main()
