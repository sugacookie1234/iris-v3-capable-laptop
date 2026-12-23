"""Show a reply while the model is still writing it, without ever showing what IRIS would retract.

The provider reports text as it arrives through a context-local callback (no change to the model
registry's interface). The engine forwards it to a SentenceStream, which releases only whole
sentences, and only while every released sentence passes the host's check (e.g. the unverified
"I ran the tests" claim guard). Text before a tool call is retracted, because the model has not
seen the tool's result yet. Anything that can replace the final reply (a failed tool, a host
summary) is known before the final model call starts, and the engine does not stream then.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import re
import threading
from typing import Callable

_listener: ContextVar[Callable[[str | None], None] | None] = ContextVar("iris_stream_listener", default=None)

# A sentence ends at . ! ? or a line break, followed by whitespace; decimals like 2.5 do not end one.
_BOUNDARY = re.compile(r"(?<!\d)[.!?…](?=\s)|\n")


def listener() -> Callable[[str | None], None] | None:
    """The callback for the current model call: text so far, or None when a tool call begins."""
    return _listener.get()


@contextmanager
def listening(callback: Callable[[str | None], None] | None):
    token = _listener.set(callback)
    try:
        yield
    finally:
        _listener.reset(token)


class SentenceStream:
    """Publishes the released prefix of a reply; thread-safe; never raises into the model call."""

    def __init__(self, publish: Callable[[str], None], check: Callable[[str], bool] | None = None):
        self._publish = publish
        self._check = check          # True means "the host would replace this": stop releasing
        self._released = ""
        self._stopped = False
        self._lock = threading.Lock()
        # Early speech: True only while the engine streams a final answer (no tools offered), so
        # text written before a tool call is never spoken. speakable holds what may be voiced now.
        self.speak_allowed = False
        self.speakable = ""

    @property
    def released(self) -> str:
        return self._released

    def feed(self, text: str) -> None:
        with self._lock:
            if self._stopped:
                return
            ends = [m.end() for m in _BOUNDARY.finditer(text)]
            if not ends:
                return
            candidate = text[:ends[-1]].strip()
            if len(candidate) <= len(self._released):
                return
            try:
                if self._check is not None and self._check(candidate):
                    self._stopped = True  # keep what was shown; the final reply replaces it
                    return
            except Exception:
                self._stopped = True
                return
            self._released = candidate
            if self.speak_allowed:
                self.speakable = candidate
            self._emit(candidate)

    def retract(self) -> None:
        """A tool call follows: what was shown was not an answer."""
        with self._lock:
            self.speakable = ""
            if self._released:
                self._released = ""
                self._emit("")

    def stop(self) -> None:
        with self._lock:
            self._stopped = True

    def _emit(self, text: str) -> None:
        try:
            self._publish(text)
        except Exception:
            pass  # a missing window must never break the answer
