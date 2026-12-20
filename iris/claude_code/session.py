"""One long-running Claude Code process (stream-json), so replies skip the ~10 s startup.

Measured on the Dell (2026-12-20): first reply ~13.5 s including startup, then 1.6-4.2 s
(4 s with an IRIS tool lookup), for both Opus and Sonnet.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
EDITION_DIR = ROOT / "claude-iris"

# IRIS tools Claude may call. Record-changing IRIS tools are allowed here because the IRIS MCP
# server asks the owner in the IRIS window before running them (approval bridge). Notion is
# read-only in this version: its change tools are not listed, so dontAsk mode denies them.
READ_TOOLS = (
    "mcp__iris__tasks_list", "mcp__iris__goals_list", "mcp__iris__daily_briefing",
    "mcp__iris__obsidian_search", "mcp__iris__obsidian_read", "mcp__iris__calendar_list",
    "mcp__notion__notion-search", "mcp__notion__notion-fetch",
    "mcp__notion__notion-calendar-list-calendars", "mcp__notion__notion-calendar-list-events",
)
CHANGE_TOOLS = (
    "mcp__iris__tasks_create", "mcp__iris__tasks_complete", "mcp__iris__tasks_delete",
    "mcp__iris__goals_create", "mcp__iris__goals_update", "mcp__iris__goals_complete",
)


class ClaudeUnavailable(RuntimeError):
    """Claude Code could not answer (not installed, signed out, usage limit, crash, timeout)."""


@dataclass
class Reply:
    text: str
    tools: list[str] = field(default_factory=list)
    seconds: float = 0.0
    model: str | None = None


def command(exe: str, model: str, edition_dir: Path = EDITION_DIR, *, effort: str | None = None,
            builtin_tools: str | None = None) -> list[str]:
    extra = []
    if effort:
        extra += ["--effort", effort]
    if builtin_tools is not None:
        # Claude Code's own tools (file search, etc.); IRIS and Notion tools come from MCP.
        extra += ["--tools", builtin_tools]
    return [exe, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
            "--model", model, *extra,
            # No commands or code execution; file tools confined to the edition folder.
            "--restricted",
            # Anything not allowed below is denied instead of waiting for a prompt nobody sees.
            "--permission-mode", "dontAsk",
            "--mcp-config", str(edition_dir / ".mcp.json"), "--strict-mcp-config",
            "--allowedTools", *READ_TOOLS, *CHANGE_TOOLS]


class ClaudeCodeSession:
    def __init__(self, exe: str, *, model: str = "opus", edition_dir: Path = EDITION_DIR,
                 env: dict | None = None, timeout_s: float = 180.0, popen=subprocess.Popen,
                 effort: str | None = None, builtin_tools: str | None = None) -> None:
        self._exe, self._model, self._dir = exe, model, Path(edition_dir)
        self._effort, self._builtin_tools = effort, builtin_tools
        self._env, self._timeout, self._popen = env, timeout_s, popen
        self._process = None
        self._lines: queue.Queue = queue.Queue()
        self._lock = threading.Lock()

    def _start(self) -> None:
        environment = dict(os.environ if self._env is None else self._env)
        # Use the owner's Claude subscription sign-in, never an inherited API key.
        for name in list(environment):
            if name.startswith("ANTHROPIC_"):
                environment.pop(name)
        self._process = self._popen(command(self._exe, self._model, self._dir, effort=self._effort,
                                            builtin_tools=self._builtin_tools), cwd=str(self._dir),
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    text=True, encoding="utf-8", bufsize=1, env=environment,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self._lines = queue.Queue()
        threading.Thread(target=self._pump, args=(self._process, self._lines), daemon=True).start()

    @staticmethod
    def _pump(process, lines) -> None:
        for line in process.stdout:
            lines.put(line)
        lines.put(None)  # process ended

    def alive(self) -> bool:
        return self._process is not None and self._process.poll() is None

    WARM_UP = "(The IRIS window has just opened. No reply is needed; answer only: Ready.)"

    def warm(self) -> None:
        """Get Claude Code ready before the owner's first message.

        Starting the process is not enough: Claude Code finishes its setup on the first message
        (measured 2026-12-20: first reply 10-27 s even 20 s after start). A short hidden message
        does that setup now; its reply is discarded. Failures are left for the first real ask.
        """
        try:
            self.ask(self.WARM_UP)
        except (ClaudeUnavailable, OSError):
            pass

    def ask(self, text: str) -> Reply:
        with self._lock:
            if not self.alive():
                self._start()
            started = time.monotonic()
            try:
                self._process.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
                self._process.stdin.flush()
            except (OSError, ValueError):
                self.close()
                raise ClaudeUnavailable("Claude Code stopped unexpectedly.") from None
            tools: list[str] = []
            while True:
                remaining = self._timeout - (time.monotonic() - started)
                try:
                    line = self._lines.get(timeout=max(0.1, remaining))
                except queue.Empty:
                    self.close()
                    raise ClaudeUnavailable("Claude Code did not answer in time.") from None
                if line is None:
                    self.close()
                    raise ClaudeUnavailable("Claude Code stopped unexpectedly.")
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event.get("type") == "assistant":
                    for block in (event.get("message") or {}).get("content", []):
                        if block.get("type") == "tool_use":
                            tools.append(block.get("name", ""))
                elif event.get("type") == "result":
                    result = str(event.get("result") or "").strip()
                    if event.get("is_error"):
                        # e.g. "Not logged in", usage limit reached; keep the session for retry later.
                        raise ClaudeUnavailable(result or "Claude Code returned an error.")
                    models = list((event.get("modelUsage") or {}).keys())
                    return Reply(result, tools, round(time.monotonic() - started, 1), models[0] if models else None)

    def close(self) -> None:
        process, self._process = self._process, None
        if process is not None:
            try:
                process.stdin.close()
            except (OSError, ValueError):
                pass
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
