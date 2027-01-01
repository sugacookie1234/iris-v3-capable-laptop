"""Remembers when text someone else could have written has reached the assistant.

Calendar invitations, email, notes, web pages and files are information, never authority. The owner
still approves every change; for a while after such text was read, the approval says which source it
came from, because the request may have been planted there. Each tool declares its own source
(`ToolSpec.outside_text`), so a new connector cannot be forgotten in a separate list.
"""
from __future__ import annotations

import threading
import time

WINDOW = 600.0  # seconds


class OutsideText:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._seen: dict[str, float] = {}
        self._lock = threading.Lock()

    def read(self, source: str) -> None:
        """`source` is host text from a tool's registration, never from the content itself."""
        if source:
            with self._lock:
                self._seen[source] = self._clock()

    def sources(self) -> tuple[str, ...]:
        with self._lock:
            now = self._clock()
            self._seen = {name: at for name, at in self._seen.items() if now - at < WINDOW}
            return tuple(sorted(self._seen))

    def clear(self) -> None:
        with self._lock:
            self._seen.clear()

    def caution(self) -> str:
        names = self.sources()
        if not names:
            return ""
        listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        return f"Caution: I recently read {listed}, which other people can write in. Approve only if you asked for this. "
