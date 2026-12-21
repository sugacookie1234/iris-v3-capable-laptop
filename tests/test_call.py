"""Free calls (iris/call): ring alert, who may answer, the call turns. No network, phone or microphone."""
import http.client
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from iris.call.service import Call, CallConfig, CallError, CallServer, place_call, ring
from iris.security import guard

TOPIC = "iris-" + "A" * 32
SETTINGS = {"IRIS_CALL_NTFY_TOPIC": TOPIC, "IRIS_CALL_PUBLIC_URL": "https://laptop.tail1234.ts.net",
            "IRIS_CALL_OWNER_LOGIN": "owner@gmail.com"}


class Opener:
    def __init__(self):
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)

        class Response(io.BytesIO):
            status = 200
        return Response(b"{}")


class Assistant:
    def __init__(self):
        self.calls = []

    def reply(self, text, history, channel, allow_search=True):
        self.calls.append((text, list(history), channel, allow_search))
        return f"You said: {text}"


class Isolated(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        patcher = patch.object(guard, "SECURITY_DIR", Path(self.tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)


class ConfigAndRingTests(Isolated):
    def test_config_needs_every_part_and_https(self):
        config = CallConfig.from_settings(SETTINGS)
        self.assertEqual((config.host, config.owner_login, config.server), ("laptop.tail1234.ts.net",
                                                                            "owner@gmail.com", "https://ntfy.sh"))
        for broken in ({}, dict(SETTINGS, IRIS_CALL_NTFY_TOPIC="short"),
                       dict(SETTINGS, IRIS_CALL_PUBLIC_URL="http://laptop.tail1234.ts.net")):
            with self.assertRaises(CallError):
                CallConfig.from_settings(broken)
        self.assertTrue(guard.is_secret_setting("IRIS_CALL_NTFY_TOPIC"))

    def test_ring_is_urgent_and_carries_no_personal_data(self):
        opener = Opener()
        ring(CallConfig.from_settings(SETTINGS), "https://laptop.tail1234.ts.net/call/abc", opener=opener)
        request = opener.requests[0]
        self.assertEqual(request.full_url, f"https://ntfy.sh/{TOPIC}")
        self.assertEqual(request.get_header("Priority"), "5")
        self.assertEqual(request.get_header("Click"), "https://laptop.tail1234.ts.net/call/abc")
        self.assertEqual(request.data, b"IRIS is calling. Tap to answer.")

    def test_no_ring_during_lockdown(self):
        (Path(self.tmp.name) / "LOCKDOWN.json").write_text("{}", encoding="utf-8")
        opener = Opener()
        with self.assertRaises(CallError):
            ring(CallConfig.from_settings(SETTINGS), "https://x/call/abc", opener=opener)
        self.assertEqual(opener.requests, [])


class ServerTests(Isolated):
    def setUp(self):
        super().setUp()
        self.config = CallConfig(TOPIC, "https://laptop.tail1234.ts.net", "owner@gmail.com", port=0)
        self.call = Call(reason="Sir, your professor replied about the extension.")
        self.assistant = Assistant()
        self.server = CallServer(self.config, self.call, {}, assistant=self.assistant,
                                 transcribe=lambda audio: audio.decode(), speak=lambda text: b"ID3fake-mp3")
        self.server.server_address = self.server.socket.getsockname()
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, *, token=None, login="owner@gmail.com",
                host="laptop.tail1234.ts.net", call_header=True):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        headers = {"Host": host}
        if login:
            headers["Tailscale-User-Login"] = login
        if call_header and method == "POST":
            headers["X-IRIS-Call"] = "1"
        connection.request(method, f"/call/{token or self.call.token}{path}", body=body, headers=headers)
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response.status, data

    def test_only_the_owner_on_the_right_link_and_host_gets_in(self):
        self.assertEqual(self.request("GET", "", token="x" * 32)[0], 404)
        self.assertEqual(self.request("GET", "", login="someone@else.com")[0], 404)
        self.assertEqual(self.request("GET", "", login=None)[0], 404)
        self.assertEqual(self.request("GET", "", host="evil.example")[0], 404)
        status, page = self.request("GET", "")
        self.assertEqual(status, 200)
        self.assertIn(b"IRIS is calling", page)
        self.assertNotIn(b"professor", page, "the reason is spoken after answering, not put in the page")
        self.assertEqual(self.request("POST", "/answer", call_header=False)[0], 403)

    def test_a_whole_call(self):
        self.assertEqual(self.request("POST", "/turn", b"hello")[0], 409)  # must answer first
        status, body = self.request("POST", "/answer")
        answer = json.loads(body)
        self.assertEqual(answer["iris"], "Sir, your professor replied about the extension.")
        status, audio = self.request("GET", f"/say/{answer['say']}")
        self.assertEqual((status, audio), (200, b"ID3fake-mp3"))
        turn = json.loads(self.request("POST", "/turn", b"what did he say")[1])
        self.assertEqual((turn["you"], turn["iris"]), ("what did he say", "You said: what did he say"))
        text, history, channel, allow_search = self.assistant.calls[0]
        self.assertEqual((channel, allow_search), ("voice", False))  # isolated assistant, no paid search
        self.assertEqual(history[0], ("assistant", "Sir, your professor replied about the extension."))
        goodbye = json.loads(self.request("POST", "/turn", b"goodbye")[1])
        self.assertTrue(goodbye["ended"])
        self.assertEqual(self.request("GET", "")[0], 410)

    def test_hang_up_and_unanswered_expiry(self):
        self.request("POST", "/answer")
        self.assertTrue(json.loads(self.request("POST", "/hangup")[1])["ended"])
        self.assertTrue(self.call.expired())
        ringing = Call(reason="")
        self.assertFalse(ringing.expired())
        self.assertTrue(ringing.expired(now=ringing.created + 121))


class PlaceCallTests(Isolated):
    def test_missed_call_sends_a_missed_alert_and_logs_no_content(self):
        opener = Opener()

        class QuietServer:
            def __init__(self, config, call, settings):
                pass

            def serve_forever(self):
                pass

            def shutdown(self):
                pass

            def server_close(self):
                pass

        with patch("iris.call.service._log") as log:
            outcome = place_call("Sir, a reason.", SETTINGS, opener=opener, server_factory=QuietServer, wait=False)
        self.assertFalse(outcome["answered"])
        self.assertEqual([r.get_header("Priority") for r in opener.requests], ["5", "3"])
        self.assertNotIn("reason", json.dumps(log.call_args.args[0]))


if __name__ == "__main__":
    unittest.main()
