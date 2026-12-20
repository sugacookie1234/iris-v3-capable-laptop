"""Time the Claude Code edition's brain on read-only questions (owner's real IRIS data, no changes).

Usage: .venv\\Scripts\\python.exe scripts\\claude_speed_check.py opus:default:default opus:low:none sonnet:low:none
Each config is model:effort:builtin-tools ("default" leaves the setting alone, "none" disables
Claude Code's own tools). Prints seconds per reply and tools used; replies are not printed.
Uses the owner's Claude subscription (a few messages per config).
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from iris.claude_code.locate import find_claude  # noqa: E402
from iris.claude_code.session import ClaudeCodeSession  # noqa: E402

QUESTIONS = (
    "Good morning.",
    "What tasks and goals do I have right now?",
    "What's on my Notion calendar tomorrow?",
    "Thanks, that's all.",
)


def run(config: str) -> None:
    model, effort, tools = (config.split(":") + ["default", "default"])[:3]
    session = ClaudeCodeSession(
        find_claude(), model=model, env=dict(os.environ),
        effort=None if effort == "default" else effort,
        builtin_tools=None if tools == "default" else ("" if tools == "none" else tools))
    try:
        started = time.monotonic()
        session.warm()  # what the edition does when the window opens
        print(f"== {config} (warm start {time.monotonic() - started:.0f}s)")
        for question in QUESTIONS:
            reply = session.ask(question)
            print(f"  {reply.seconds:5.1f}s  {len(reply.text):4d} chars  tools={reply.tools}  [{question}]")
    finally:
        session.close()


if __name__ == "__main__":
    for item in sys.argv[1:] or ["opus:default:default"]:
        run(item)
