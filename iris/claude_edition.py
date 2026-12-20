"""IRIS (Claude Code edition): the same IRIS window and data, with Claude Code as the brain.

Separate from the original program: its own launcher (start-iris-claude.bat), port (8767) and
single-instance lock, so both can run side by side. The original IRIS is unchanged.

  .venv\\Scripts\\pythonw.exe -m iris.claude_edition            (desktop window)
  .venv\\Scripts\\python.exe  -m iris.claude_edition --browser  (Chrome)
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import threading

from iris.claude_code.locate import find_claude

ROOT = Path(__file__).resolve().parents[1]
PORT = 8767

# Nothing in this edition may bill the owner. Exported values override the saved settings
# (local_config.effective_environment), so these switch off, for this program only:
# Fish Audio recognition (local Whisper hears instead, saving the owner's monthly Fish credits
# for the voice), OpenRouter web search (charged per search even on free models) and SMS
# reminders (Twilio). Fish speech stays on: the owner's plan includes 800 credits a month, and
# when they run out the window falls back to the Windows voice. The free OpenRouter ":free"
# model stays as the backup brain, and Claude runs on the owner's subscription sign-in (the
# session strips ANTHROPIC_* keys).
FREE_ONLY = {
    "IRIS_STT_PROVIDER": "local",
    "IRIS_WEB_SEARCH": "false",
    "IRIS_AUTO_REMINDER_SMS": "false",
}


def apply_free_only(environ=os.environ) -> None:
    environ.update(FREE_ONLY)


def build_runtime(model: str):
    """IRIS's normal runtime on the shared data, answering through Claude Code."""
    from iris.claude_code.approvals import ApprovalBridge
    from iris.claude_code.brain import ClaudeBrain
    from iris.claude_code.session import ClaudeCodeSession
    from iris.desktop.runtime import DesktopRuntime

    exe = find_claude()
    if not exe:
        raise RuntimeError("Claude Code was not found. Install or update the Claude desktop app.")
    runtime = DesktopRuntime()
    bridge = ApprovalBridge(lambda summary: runtime.approve(summary))
    environment = dict(os.environ, **bridge.environment())
    # Speed (measured 2026-12-20, scripts/claude_speed_check.py): low effort and no Claude Code
    # built-in tools (IRIS and Notion tools then load directly, without a ToolSearch step) cut a
    # Notion calendar question from 12.0 s to 8.8 s and a tasks question from 7.3 s to 3.7 s.
    session = ClaudeCodeSession(exe, model=model, env=environment,
                                effort=os.environ.get("IRIS_CLAUDE_EFFORT", "low") or None,
                                builtin_tools="")
    runtime.brain = ClaudeBrain(runtime.brain, session)
    threading.Thread(target=session.warm, name="claude-warm-up", daemon=True).start()
    runtime.brain._runtime_context = (
        runtime.brain._runtime_context
        + " This is the Claude Code edition of IRIS: Claude answers through Claude Code with IRIS's "
          "tools and Notion (read-only). Record changes are confirmed in this window.")
    original_close = runtime.close

    def close():
        runtime.brain.close()
        bridge.close()
        original_close()
    runtime.close = close
    return runtime


def main(argv=None) -> int:
    from iris.local_temp import keep_temp_local
    keep_temp_local()
    apply_free_only()
    parser = argparse.ArgumentParser(description="IRIS with Claude Code as the brain.")
    parser.add_argument("--browser", action="store_true", help="Open in Google Chrome instead of a window.")
    parser.add_argument("--model", default=os.environ.get("IRIS_CLAUDE_MODEL", "opus"),
                        help="Claude model alias (opus, sonnet, haiku).")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args(argv)
    from iris.desktop.instance import AlreadyRunning, instance_guard
    try:
        # A separate lock from the original IRIS, which locks the repository root.
        with instance_guard(ROOT / "claude-iris"):
            runtime = build_runtime(args.model)
            if args.browser:
                return _browser(runtime, args.port)
            import webview
            from iris.desktop.app import run_window
            run_window(webview, runtime, args.port)
    except AlreadyRunning:
        print("IRIS (Claude Code edition) is already running.")
    return 0


def _browser(runtime, port) -> int:
    import threading
    from iris.desktop.server import DesktopServer, open_browser
    server = DesktopServer(("127.0.0.1", port), runtime)
    print(f"IRIS (Claude Code edition) is ready at http://127.0.0.1:{port}", flush=True)
    threading.Timer(0.5, open_browser, args=(server.bootstrap_url(),)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    from iris.local_temp import persistent_caches
    persistent_caches()
    raise SystemExit(main())
