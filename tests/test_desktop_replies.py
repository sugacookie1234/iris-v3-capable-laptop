"""A chat reply lost on its way to the window can be collected, and the message never runs twice."""
import http.client
import http.server
import json
import socket
import threading
import time
from types import SimpleNamespace
import unittest

from iris.brain.llm import LLMMessage, LLMRequest, MessageRole
from iris.brain.providers.openai_compatible import OpenAICompatibleConfig, OpenAICompatibleError, OpenAICompatibleProvider
from iris.brain.streaming import listening
from iris.desktop.server import DesktopServer

TURN = "a1" * 16


class LostReplyTests(unittest.TestCase):
    def setUp(self):
        self.calls, self.gate = [], threading.Event()

        def chat(text, mode):
            self.calls.append(text)
            self.gate.wait(5)
            if text == "bad":
                raise ValueError("Synthetic refusal.")
            return {"reply": "Task added, sir."}
        self.server = DesktopServer(("127.0.0.1", 0), SimpleNamespace(chat=chat, settings={}))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.headers = {"Cookie": "iris_session=" + self.server.session, "Content-Type": "application/json", "X-IRIS-Request": "1"}

    def call(self, method, path, value=None, paired=True):
        link = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=8)
        self.addCleanup(link.close)
        link.request(method, path, json.dumps(value) if value is not None else None, self.headers if paired else {})
        answer = link.getresponse()
        return answer.status, json.loads(answer.read() or b"{}")

    def send_and_lose(self, text):
        body = json.dumps({"text": text, "mode": "auto", "turn": TURN}).encode()
        head = "".join(f"{k}: {v}\r\n" for k, v in self.headers.items())
        link = socket.create_connection(self.server.server_address, timeout=5)
        link.sendall(f"POST /api/chat HTTP/1.1\r\nHost: 127.0.0.1:{self.server.server_address[1]}\r\n{head}"
                     f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
        for _ in range(200):
            if self.calls:
                break
            time.sleep(.02)
        link.close()  # the window never sees this response

    def collect(self):
        for _ in range(200):
            status, seen = self.call("GET", "/api/chat/reply?turn=" + TURN)
            if seen["state"] != "working":
                return status, seen
            time.sleep(.02)

    def test_lost_reply_is_collected_and_the_message_runs_once(self):
        self.send_and_lose("Add a task")
        self.assertEqual(self.call("GET", "/api/chat/reply?turn=" + TURN)[1], {"state": "working"})
        self.assertEqual(self.call("POST", "/api/chat", {"text": "Add a task", "turn": TURN})[0], 409)
        self.gate.set()
        self.assertEqual(self.collect()[1], {"state": "done", "status": 200, "reply": {"reply": "Task added, sir."}})
        self.assertEqual(self.call("POST", "/api/chat", {"text": "Add a task", "turn": TURN})[0], 409)
        self.assertEqual(self.calls, ["Add a task"])

    def test_a_lost_error_is_collected_too(self):
        self.gate.set()
        self.send_and_lose("bad")
        seen = self.collect()[1]
        self.assertEqual((seen["state"], seen["status"], seen["reply"]), ("done", 400, {"error": "Synthetic refusal."}))

    def test_a_turn_the_window_gave_up_on_is_refused_if_it_arrives_late(self):
        self.gate.set()
        self.assertEqual(self.call("GET", "/api/chat/reply?turn=" + TURN)[1], {"state": "unknown"})
        self.call("GET", "/api/chat/reply?turn=" + TURN + "&give_up=1")
        self.assertEqual(self.call("POST", "/api/chat", {"text": "late", "turn": TURN})[0], 409)
        self.assertEqual(self.calls, [])

    def test_pairing_and_a_valid_turn_are_required(self):
        self.assertEqual(self.call("GET", "/api/chat/reply?turn=" + TURN, paired=False)[0], 403)
        self.assertEqual(self.call("GET", "/api/chat/reply?turn=../x")[0], 400)
        self.assertEqual(self.call("POST", "/api/chat", {"text": "x", "turn": "no"})[0], 400)


class StalledModelTests(unittest.TestCase):
    """A provider that keeps the line busy without ever answering must not hold a chat for good."""

    def provider(self, lines):
        class Busy(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.end_headers()
                try:
                    for line in lines():
                        self.wfile.write(line)
                        self.wfile.flush()
                        time.sleep(.1)
                except OSError:
                    pass

            def log_message(self, *args):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Busy)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return OpenAICompatibleProvider(OpenAICompatibleConfig(
            "synthetic", f"http://127.0.0.1:{server.server_address[1]}", timeout_seconds=.6))

    def ask(self, provider, streaming):
        request = LLMRequest("synthetic", (LLMMessage(MessageRole.USER, "hello"),))
        begun = time.monotonic()
        try:
            with listening((lambda text: None) if streaming else None):
                return provider.generate(request), time.monotonic() - begun
        except OpenAICompatibleError as error:
            return str(error), time.monotonic() - begun

    def test_keep_alive_comments_do_not_restart_the_limit(self):
        busy = self.provider(lambda: (b": PROCESSING\n\n" for _ in range(100)))
        for streaming in (True, False):
            with self.subTest(streaming=streaming):
                said, seconds = self.ask(busy, streaming)
                self.assertIn("timed out", said)
                self.assertLess(seconds, 4)

    def test_a_slow_answer_that_keeps_coming_is_still_accepted(self):
        words = [b'data: {"choices":[{"delta":{"content":"word "}}]}\n\n'] * 10 + [b"data: [DONE]\n\n"]
        answer, seconds = self.ask(self.provider(lambda: words), True)
        self.assertGreater(seconds, .6)  # longer than one limit
        self.assertEqual(answer.text.count("word"), 10)


if __name__ == "__main__":
    unittest.main()
