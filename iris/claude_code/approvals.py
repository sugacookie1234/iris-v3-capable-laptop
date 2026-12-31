"""Approval bridge: record changes requested by Claude Code are confirmed in the IRIS window.

In non-interactive mode Claude Code has nobody to show permission prompts to, so the IRIS MCP
server (a child of Claude Code) asks this small loopback endpoint instead, which shows the
change in the IRIS window through the runtime's normal approval dialog and waits for the owner.
Only requests carrying the per-launch random token are accepted; any error means "no".
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import threading
import urllib.request

TOKEN_HEADER = "X-IRIS-Approval-Token"
MAX_BODY = 8 * 1024


class ApprovalBridge:
    def __init__(self, ask) -> None:
        """`ask(summary) -> bool` shows the change to the owner and returns their decision."""
        self.token = secrets.token_urlsafe(32)
        bridge = self

        class Handler(BaseHTTPRequestHandler):
            wbufsize = 65536  # headers and body in one write; see iris/desktop/server.py

            def log_message(self, *_):
                pass

            def do_POST(self):
                approved = False
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if (self.path == "/approve" and 0 < length <= MAX_BODY
                            and secrets.compare_digest(self.headers.get(TOKEN_HEADER, ""), bridge.token)):
                        body = json.loads(self.rfile.read(length))
                        summary = str(body.get("summary", ""))[:2000]
                        approved = bool(summary) and ask("Claude asks to: " + summary) is True
                    else:
                        self.send_response(403)
                        self.end_headers()
                        return
                except Exception:
                    approved = False
                payload = json.dumps({"approved": approved}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}/approve"

    def environment(self) -> dict[str, str]:
        """Passed to Claude Code, which passes it on to the IRIS MCP server it starts."""
        return {"IRIS_APPROVAL_URL": self.url, "IRIS_APPROVAL_TOKEN": self.token}

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


def ask_owner(url: str, token: str, summary: str, *, timeout: float = 120.0) -> bool:
    """Used by the IRIS MCP server: True only on an explicit approval from the window."""
    request = urllib.request.Request(url, data=json.dumps({"summary": summary}).encode(), method="POST",
                                     headers={"Content-Type": "application/json", TOKEN_HEADER: token})
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=timeout) as response:
            return json.loads(response.read(MAX_BODY)).get("approved") is True
    except Exception:
        return False
