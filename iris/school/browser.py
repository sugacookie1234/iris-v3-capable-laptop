"""Read school pages through a dedicated Edge profile the owner signs into themselves.

Security model:
- A separate profile (IRIS_SCHOOL_PROFILE, default .local/school-browser): the owner's everyday
  browser and its sessions are never touched. The owner signs in there once; Microsoft's
  "stay signed in" keeps later reads quiet.
- IRIS never types, clicks or submits. It opens allowlisted pages (guard.SITES) and runs only the
  fixed read-only scripts below; no model-supplied code ever runs in the page.
- Every page is classified (guard.classify). A sign-in or Authenticator page: IRIS stops, shows
  the window and leaves it to the owner. Anything else unexpected: IRIS blanks the page, closes
  the browser and reports the host (lockdown of this session).
- The DevTools port only exists while IRIS reads: the browser is closed after each successful
  read. Page text is parsed here and only the small structured result leaves this module; no
  screenshots or raw pages are saved.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import threading
import time
from typing import Callable
from urllib.request import ProxyHandler, build_opener

from iris.school import guard

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ROOT / ".local" / "school-browser"
EDGE_PATHS = (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")

# The only scripts IRIS runs in a school page. All of them read; none change the page.
JS_STATE = ("JSON.stringify({u: location.href, r: document.readyState, "
            "t: (document.body ? document.body.innerText : '').slice(0, 4000)})")
JS_HTML = "document.documentElement.outerHTML.slice(0, 3000000)"
JS_READY = {
    "outlook": "document.querySelectorAll('[role=option]').length > 0",
    "moodle": "document.querySelector('[data-region=\"event-list-content\"], .eventlist, .calendarwrapper') !== null",
    "schedule": "document.querySelector('[id^=\"win0divDERIVED_REGFRM1_DESCR20\"], .PSGROUPBOXWBO') !== null",
    "grades": "document.querySelector('table[id*=\"TERM_CLASSES\"]') !== null",
}
READ_ONLY_SCRIPTS = frozenset({JS_STATE, JS_HTML, *JS_READY.values()})


class SchoolError(RuntimeError):
    pass


class NeedsSignIn(SchoolError):
    pass


@dataclass
class PageRead:
    site: str
    url: str
    html: str


class _Session:
    """A minimal DevTools (CDP) client over websockets; one page target."""

    def __init__(self, websocket_url: str, connect=None):
        if connect is None:
            from websockets.sync.client import connect
        self._socket = connect(websocket_url, max_size=16 * 1024 * 1024, open_timeout=10)
        self._next = 0

    def call(self, method: str, params: dict | None = None, timeout: float = 30.0) -> dict:
        self._next += 1
        ident = self._next
        self._socket.send(json.dumps({"id": ident, "method": method, "params": params or {}}))
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise SchoolError(f"The school browser did not answer ({method}).")
            message = json.loads(self._socket.recv(timeout=remaining))
            if message.get("id") == ident:
                if "error" in message:
                    raise SchoolError(f"The school browser refused {method}.")
                return message.get("result", {})

    def evaluate(self, script: str):
        if script not in READ_ONLY_SCRIPTS:  # defence in depth: nothing else ever runs in the page
            raise SchoolError("Only IRIS's fixed read-only page scripts may run.")
        result = self.call("Runtime.evaluate", {"expression": script, "returnByValue": True})
        return result.get("result", {}).get("value")

    def close(self):
        try:
            self._socket.close()
        except Exception:
            pass


class SchoolBrowser:
    def __init__(self, settings=None, *, launch: Callable | None = None, session_factory: Callable | None = None,
                 sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic):
        self.settings = dict(settings or {})
        self.profile = Path(self.settings.get("IRIS_SCHOOL_PROFILE") or DEFAULT_PROFILE).expanduser()
        self._launch = launch or self._launch_edge
        self._session_factory = session_factory or _Session
        self._sleep, self._clock = sleep, clock
        self._lock = threading.Lock()

    # --- browser process --------------------------------------------------------------------

    def _edge(self) -> str:
        configured = self.settings.get("IRIS_SCHOOL_BROWSER_PATH")
        for path in ([configured] if configured else []) + list(EDGE_PATHS):
            if path and Path(path).is_file():
                return path
        raise SchoolError("Microsoft Edge was not found; set IRIS_SCHOOL_BROWSER_PATH.")

    def _launch_edge(self, url: str) -> None:
        self.profile.mkdir(parents=True, exist_ok=True)
        subprocess.Popen([self._edge(), f"--user-data-dir={self.profile}", "--remote-debugging-port=0",
                          "--remote-debugging-address=127.0.0.1", "--no-first-run",
                          "--no-default-browser-check", "--disable-sync", url],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def _endpoint(self) -> str | None:
        """The page target's DevTools address, from the profile's DevToolsActivePort file."""
        try:
            port = int((self.profile / "DevToolsActivePort").read_text(encoding="ascii").split()[0])
        except (OSError, ValueError, IndexError):
            return None
        opener = build_opener(ProxyHandler({}))  # loopback only, never through a proxy
        try:
            with opener.open(f"http://127.0.0.1:{port}/json/list", timeout=3) as response:
                targets = json.loads(response.read())
        except (OSError, ValueError):
            return None
        pages = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl", "").startswith(
            f"ws://127.0.0.1:{port}/")]
        return pages[0]["webSocketDebuggerUrl"] if pages else None

    def _connect(self, url: str):
        endpoint = self._endpoint()
        if endpoint is None:
            self._launch(url)
            deadline = self._clock() + 15
            while endpoint is None and self._clock() < deadline:
                self._sleep(0.25)
                endpoint = self._endpoint()
        if endpoint is None:
            raise SchoolError("The school browser did not start.")
        return self._session_factory(endpoint)

    # --- reading ----------------------------------------------------------------------------

    def read(self, site: str, *, timeout: float = 40.0) -> PageRead:
        from iris.security.guard import LockdownActive, ensure_not_locked
        try:
            ensure_not_locked("the school browser")
        except LockdownActive as locked:
            raise SchoolError(str(locked)) from None
        url = guard.site_url(site)
        with self._lock:
            session = self._connect(url)
            keep_open = False
            try:
                session.call("Page.enable")
                session.call("Page.navigate", {"url": url})
                deadline = self._clock() + timeout
                while True:
                    state = json.loads(session.evaluate(JS_STATE) or "{}")
                    kind = guard.classify(state.get("u", ""), state.get("t", ""), self.settings)
                    if kind == "sign_in":
                        keep_open = True  # the owner finishes the sign-in in this window
                        self._show(session)
                        raise NeedsSignIn(
                            "School sign-in needed. I've opened the IRIS school browser: sign in there and "
                            "approve the request in Microsoft Authenticator on your phone, then ask me again. "
                            "I never see your password or codes.")
                    if kind == "blocked":
                        self._lockdown(session)
                        host = guard._host(state.get("u", "")) or "a non-HTTPS page"
                        raise SchoolError(f"The school browser was sent to an unexpected page ({host}); "
                                          "I stopped and closed it. Nothing was entered or submitted.")
                    if state.get("r") == "complete" and session.evaluate(JS_READY[site]):
                        return PageRead(site, state.get("u", ""), session.evaluate(JS_HTML) or "")
                    if self._clock() >= deadline:
                        raise SchoolError(f"The {site} page did not finish loading.")
                    self._sleep(0.5)
            finally:
                if not keep_open:
                    self._close_browser(session)
                session.close()

    def _show(self, session) -> None:
        try:
            window = session.call("Browser.getWindowForTarget")
            session.call("Browser.setWindowBounds", {"windowId": window["windowId"],
                                                     "bounds": {"windowState": "normal"}})
            session.call("Page.bringToFront")
        except SchoolError:
            pass

    def _lockdown(self, session) -> None:
        try:
            session.call("Page.navigate", {"url": "about:blank"})
        except SchoolError:
            pass

    def _close_browser(self, session) -> None:
        """Close the school browser so its DevTools port does not stay open between reads."""
        try:
            session.call("Browser.close", timeout=5)
        except Exception:
            pass
        for _ in range(8):
            if self._endpoint() is None:
                return
            self._sleep(0.25)
        try:  # fallback: close every page tab; the browser exits with its last tab
            port = int((self.profile / "DevToolsActivePort").read_text(encoding="ascii").split()[0])
            opener = build_opener(ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{port}/json/list", timeout=3) as response:
                targets = json.loads(response.read())
            for target in targets:
                if target.get("type") == "page" and target.get("id"):
                    opener.open(f"http://127.0.0.1:{port}/json/close/{target['id']}", timeout=3).close()
        except (OSError, ValueError, IndexError):
            pass

    def open_for_sign_in(self, site: str = "outlook") -> None:
        """The owner's one-time sign-in: open the school profile on the site and leave it to them."""
        url = guard.site_url(site)
        if self._endpoint() is None:
            self._launch(url)
        else:
            session = self._connect(url)
            try:
                session.call("Page.navigate", {"url": url})
                self._show(session)
            finally:
                session.close()


def profile_exists(settings=None) -> bool:
    profile = Path((settings or {}).get("IRIS_SCHOOL_PROFILE") or DEFAULT_PROFILE).expanduser()
    return (profile / "Default").is_dir()


def enabled(settings) -> bool:
    return str((settings or {}).get("IRIS_SCHOOL_BROWSER", os.environ.get("IRIS_SCHOOL_BROWSER", "false"))).lower() == "true"
