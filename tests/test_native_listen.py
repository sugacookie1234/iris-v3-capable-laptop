"""Server-side listening for pages that cannot open the microphone (fake audio only)."""
import io
import threading
import unittest
import wave

from iris.desktop.native_listen import ListenBusy, NativeListener, SpeechEndpoint


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        # Real time always moves on; a stalled fake clock would make the recorder wait forever.
        self.now += 0.005
        return self.now


class FakeAudio:
    """Feeds 40 ms blocks: `levels` gives each block's amplitude; the clock advances per block."""

    def __init__(self, clock, levels, devices=None):
        self.clock, self.levels, self.opened = clock, list(levels), []
        self.devices = devices or [{"name": "Microphone Array (Realtek)", "max_input_channels": 2}]

    def query_devices(self, device=None, kind=None):
        if device is not None:
            return self.devices[device]
        if kind is not None:
            return {"name": "Default", "max_input_channels": 1, "default_samplerate": 48000}
        return self.devices

    def InputStream(self, **options):
        audio = self
        audio.opened.append(options)

        class Stream:
            def __enter__(self):
                for level in audio.levels:
                    audio.clock.now += 0.04
                    options["callback"]([[level]] * 640, 640, None, None)
                return self

            def __exit__(self, *_):
                return False
        return Stream()


class SpeechEndpointTests(unittest.TestCase):
    def test_quiet_room_times_out(self):
        endpoint = SpeechEndpoint(initial_silence_ms=1000)
        decisions = [endpoint.update(0.001, t) for t in range(40, 1200, 40)]
        self.assertIn("quiet", decisions)
        self.assertFalse(endpoint.heard_speech)

    def test_speech_then_pause_ends_the_request(self):
        endpoint = SpeechEndpoint(end_silence_ms=1100)
        times = range(40, 4000, 40)
        decisions = [endpoint.update(0.2 if t < 1000 else 0.001, t) for t in times]
        self.assertEqual([d for d in decisions if d][0], "speech")
        self.assertTrue(endpoint.heard_speech)

    def test_a_click_is_not_speech(self):
        endpoint = SpeechEndpoint()
        endpoint.update(0.5, 40)  # one loud 40 ms block, below min_speech_ms
        self.assertFalse(endpoint.heard_speech)


class NativeListenerTests(unittest.TestCase):
    def listener(self, levels, **kwargs):
        clock = FakeClock()
        audio = FakeAudio(clock, levels, **kwargs)
        return NativeListener(audio_module=audio, clock=clock), audio

    def test_speech_returns_16k_mono_wav(self):
        listener, _ = self.listener([0.2] * 20 + [0.0] * 40)
        status, audio = listener.listen()
        self.assertEqual(status, "speech")
        with wave.open(io.BytesIO(audio)) as recording:
            self.assertEqual((recording.getnchannels(), recording.getframerate(), recording.getsampwidth()),
                             (1, 16000, 2))

    def test_silence_is_discarded(self):
        listener, _ = self.listener([0.0] * 200)
        self.assertEqual(listener.listen(initial_silence_ms=2000), ("quiet", None))

    def test_speech_without_a_pause_ends_at_the_time_limit(self):
        listener, _ = self.listener([0.2] * 30)
        status, audio = listener.listen(max_ms=1000)
        self.assertEqual(status, "speech")
        self.assertIsNotNone(audio)

    def test_cancel_during_recording(self):
        clock = FakeClock()
        listener = None

        class CancellingAudio(FakeAudio):
            def InputStream(self, **options):
                stream = super().InputStream(**options)
                listener.cancel()
                return stream

        audio = CancellingAudio(clock, [0.2] * 30)
        listener = NativeListener(audio_module=audio, clock=clock)
        self.assertEqual(listener.listen(), ("cancelled", None))

    def test_manual_mode_keeps_recording_until_stop_or_limit(self):
        listener, _ = self.listener([0.0] * 60)
        status, audio = listener.listen(auto_stop=False, max_ms=1000)
        self.assertEqual(status, "speech")  # push-to-talk sends what was held, like the browser
        self.assertIsNotNone(audio)

    def test_uses_the_clap_listeners_device_by_name(self):
        devices = [{"name": "Speakers", "max_input_channels": 0},
                   {"name": "Microphone Array (Realtek)", "max_input_channels": 2}]
        listener, audio = self.listener([0.0] * 30, devices=devices)
        listener.listen(device="Microphone Array", initial_silence_ms=1000)
        self.assertEqual(audio.opened[0]["device"], 1)
        listener.listen(device=None, initial_silence_ms=1000)
        self.assertIsNone(audio.opened[1]["device"])

    def test_device_that_refuses_16k_is_recorded_at_its_own_rate(self):
        clock = FakeClock()

        class PickyAudio(FakeAudio):
            def InputStream(self, **options):
                if options["samplerate"] == 16000:
                    raise RuntimeError("Invalid sample rate [PaErrorCode -9997]")
                return super().InputStream(**options)

        audio = PickyAudio(clock, [0.0] * 30 + [0.2] * 30 + [0.0] * 150,
                           devices=[{"name": "Mic (WASAPI)", "max_input_channels": 1, "default_samplerate": 48000}])
        listener = NativeListener(audio_module=audio, clock=clock)
        status, recording = listener.listen(device="Mic (WASAPI)")
        self.assertEqual(status, "speech")
        self.assertEqual(audio.opened[-1]["samplerate"], 48000)
        with wave.open(io.BytesIO(recording)) as result:
            self.assertEqual(result.getframerate(), 16000)
            # 640-sample blocks are 13.3 ms at 48 kHz; the pause ends it after 1.1 s, resampled to 16 kHz
            # all speech blocks are kept, and nothing beyond what the fake microphone delivered
            self.assertGreater(result.getnframes(), 30 * 640 / 3)
            self.assertLessEqual(result.getnframes(), 210 * 640 / 3)

    def test_exclusive_device_in_use_falls_back_to_shared_default(self):
        clock = FakeClock()

        class BusyExclusive(FakeAudio):
            def InputStream(self, **options):
                if options["device"] is not None:
                    raise RuntimeError("Error opening InputStream: Invalid device [PaErrorCode -9996]")
                return super().InputStream(**options)

        devices = [{"name": "Microphone Array 1 (Realtek HD Audio Mic input with SST)",
                    "max_input_channels": 2, "default_samplerate": 48000}]
        audio = BusyExclusive(clock, [0.2] * 20 + [0.0] * 40, devices=devices)
        listener = NativeListener(audio_module=audio, clock=clock)
        status, _ = listener.listen(device="Microphone Array 1 (Realtek HD Audio Mic input with SST)")
        self.assertEqual(status, "speech")
        self.assertIsNone(audio.opened[-1]["device"])
        self.assertIsNone(listener.last_capture["device"])

    def test_borrows_the_open_standby_stream_instead_of_opening_another(self):
        class Standby:
            def __init__(self):
                self.released = False

            def capturing(self):
                return "Microphone Array 1 (Realtek HD Audio Mic input with SST)"

            def borrow_audio(self, receiver):
                for level in [0.2] * 60 + [0.0] * 200:  # 44.1 kHz standby blocks of 1764 samples
                    receiver([[level]] * 1764)
                return lambda: setattr(self, "released", True)

        clock = FakeClock()
        audio = FakeAudio(clock, [])
        standby = Standby()
        listener = NativeListener(audio_module=audio, clock=clock, standby=standby)
        status, recording = listener.listen(device="anything")
        self.assertEqual(status, "speech")
        self.assertEqual(audio.opened, [], "no second microphone stream")
        self.assertTrue(standby.released)
        self.assertEqual(listener.last_capture["rate"], 44100)
        self.assertTrue(listener.last_capture["device_name"].startswith("standby: "))
        with wave.open(io.BytesIO(recording)) as result:
            self.assertEqual(result.getframerate(), 16000)

    def test_real_clap_listener_shares_only_while_borrowed(self):
        from iris.desktop.clap_listener import NativeClapListener
        standby = NativeClapListener(audio_backend=object())
        self.assertIsNone(standby.capturing())
        with self.assertRaises(RuntimeError):
            standby.borrow_audio(lambda data: None)
        standby._active, standby._device = True, "Mic"
        self.assertEqual(standby.capturing(), "Mic")
        release = standby.borrow_audio(lambda data: None)
        with self.assertRaises(RuntimeError):
            standby.borrow_audio(lambda data: None)  # one borrower at a time
        release()
        self.assertIsNone(standby._audio_tap)

    def test_clap_echo_at_the_start_is_not_taken_as_speech(self):
        # 0.32 s of loud clap tail, then quiet: hands-free listening must wait for real speech.
        listener, _ = self.listener([0.5] * 8 + [0.001] * 200)
        self.assertEqual(listener.listen(initial_silence_ms=3000), ("quiet", None))

    def test_one_recording_at_a_time(self):
        listener, _ = self.listener([0.0])
        listener._busy = True
        with self.assertRaises(ListenBusy):
            listener.listen()


class ListenEndpointTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from iris.desktop.runtime import DesktopRuntime
        from iris.desktop.server import DesktopServer
        from tests.test_desktop import FakeBrain
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        app = DesktopRuntime(settings={'IRIS_PROVIDER_URL': 'http://127.0.0.1:9', 'IRIS_MODEL': 'synthetic',
                                       'IRIS_TIMEZONE': 'America/New_York'}, data_dir=temp.name, brain=FakeBrain())
        self.server = DesktopServer(('127.0.0.1', 0), app)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def post(self, body, authenticated=True):
        import http.client
        import json
        connection = http.client.HTTPConnection(*self.server.server_address)
        self.addCleanup(connection.close)
        headers = {'Content-Type': 'application/json'}
        if authenticated:
            headers.update({'Cookie': 'iris_session=' + self.server.session, 'X-IRIS-Request': '1'})
        connection.request('POST', '/api/listen', json.dumps(body), headers)
        response = connection.getresponse()
        return response.status, json.loads(response.read() or b'{}')

    def use_microphone(self, levels):
        clock = FakeClock()
        self.server.native_listener = NativeListener(audio_module=FakeAudio(clock, levels), clock=clock)

    def test_speech_is_transcribed_with_the_normal_pipeline(self):
        from unittest.mock import patch
        self.use_microphone([0.2] * 20 + [0.0] * 40)
        with patch('iris.desktop.server.transcribe', return_value='what is on my plate') as recognize, \
             patch('iris.desktop.server.speech_status', return_value={'engine': 'local'}):
            status, body = self.post({'auto_stop': True})
        self.assertEqual(status, 200)
        self.assertEqual(body, {'status': 'speech', 'text': 'what is on my plate', 'speech': {'engine': 'local'}})
        self.assertEqual(recognize.call_args.args[2], 'audio/wav')

    def test_silence_uploads_nothing(self):
        from unittest.mock import patch
        self.use_microphone([0.0] * 200)
        with patch('iris.desktop.server.transcribe') as recognize:
            status, body = self.post({'auto_stop': True, 'initial_silence_ms': 2000})
        self.assertEqual((status, body), (200, {'status': 'quiet'}))
        recognize.assert_not_called()

    def test_requires_the_paired_session_and_valid_values(self):
        self.use_microphone([0.0] * 10)
        self.assertEqual(self.post({}, authenticated=False)[0], 403)
        self.assertEqual(self.post({'max_ms': 999999})[0], 400)
        self.assertEqual(self.post({'device': 7})[0], 400)


if __name__ == "__main__":
    unittest.main()
