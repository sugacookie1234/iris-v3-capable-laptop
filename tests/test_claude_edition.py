"""IRIS (Claude Code edition): session protocol, fallback, approval bridge, discovery."""
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from iris.brain.engine import BrainResult
from iris.brain.router import route_message
from iris.claude_code.approvals import ApprovalBridge, ask_owner
from iris.claude_code.brain import FALLBACK_NOTICE, ClaudeBrain
from iris.claude_code.locate import find_claude
from iris.claude_code.session import CHANGE_TOOLS, ClaudeCodeSession, ClaudeUnavailable, command


class FakeProcess:
    """Mimics `claude -p --input-format stream-json --output-format stream-json`."""

    def __init__(self, replies, *_, **kwargs):
        self.kwargs, self.replies, self.sent = kwargs, list(replies), []
        self._out_r, self._out_w = os.pipe()
        self.stdout = io.TextIOWrapper(os.fdopen(self._out_r, "rb"), encoding="utf-8")
        self._writer = os.fdopen(self._out_w, "w", encoding="utf-8")
        self.returncode = None
        process = self

        class Stdin:
            def write(self, line):
                process.sent.append(json.loads(line))
                events = process.replies.pop(0)
                for event in events:
                    process._writer.write(json.dumps(event) + "\n")
                process._writer.flush()

            def flush(self):
                pass

            def close(self):
                process._writer.close()
                process.returncode = 0
        self.stdin = Stdin()

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        return 0

    def kill(self):
        self.returncode = -9


def answer(text, tools=()):
    return [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name} for name in tools]}},
            {"type": "result", "is_error": False, "result": text, "modelUsage": {"claude-opus-5-5": {}}}]


class SessionTests(unittest.TestCase):
    def session(self, replies):
        made = []

        def popen(*args, **kwargs):
            made.append(FakeProcess(replies, *args, **kwargs))
            return made[-1]
        return ClaudeCodeSession("claude.exe", popen=popen, timeout_s=5, env={"ANTHROPIC_API_KEY": "x", "PATH": "p"}), made

    def test_one_process_answers_several_messages(self):
        session, made = self.session([answer("Hello, sir."), answer("Two tasks.", ["mcp__iris__tasks_list"])])
        self.assertEqual(session.ask("hi").text, "Hello, sir.")
        reply = session.ask("tasks?")
        self.assertEqual((reply.text, reply.tools, reply.model), ("Two tasks.", ["mcp__iris__tasks_list"], "claude-opus-5-5"))
        self.assertEqual(len(made), 1, "the session is reused, not restarted")
        self.assertEqual(made[0].sent[1]["message"]["content"], "tasks?")

    def test_subscription_sign_in_is_used_not_an_api_key(self):
        session, made = self.session([answer("ok")])
        session.ask("hi")
        self.assertNotIn("ANTHROPIC_API_KEY", made[0].kwargs["env"])

    def test_errors_become_unavailable(self):
        session, _ = self.session([[{"type": "result", "is_error": True, "result": "Not logged in · Please run /login"}]])
        with self.assertRaisesRegex(ClaudeUnavailable, "Not logged in"):
            session.ask("hi")

    def test_command_is_restricted_and_denies_unlisted_tools(self):
        args = command("claude.exe", "opus", Path("D:/x/claude-iris"))
        for flag in ("--restricted", "--strict-mcp-config", "dontAsk", "stream-json"):
            self.assertIn(flag, args)
        self.assertNotIn("mcp__notion__notion-calendar-create-events", args)
        self.assertTrue(set(CHANGE_TOOLS) <= set(args))
        self.assertNotIn("--effort", args)
        self.assertNotIn("--tools", args)

    def test_speed_options_set_effort_and_remove_builtin_tools(self):
        args = command("claude.exe", "opus", Path("D:/x/claude-iris"), effort="low", builtin_tools="")
        self.assertEqual(args[args.index("--effort") + 1], "low")
        self.assertEqual(args[args.index("--tools") + 1], "")
        self.assertIn("--restricted", args)

    def test_warm_up_answers_a_hidden_message_and_keeps_the_process(self):
        session, made = self.session([answer("Ready."), answer("Hello, sir.")])
        session.warm()
        self.assertEqual(made[0].sent[0]["message"]["content"], ClaudeCodeSession.WARM_UP)
        self.assertEqual(session.ask("hi").text, "Hello, sir.")
        self.assertEqual(len(made), 1)

    def test_failed_warm_up_is_left_for_the_first_message(self):
        session, _ = self.session([[{"type": "result", "is_error": True, "result": "Not logged in"}]])
        session.warm()  # no exception


class FakeFallback:
    def __init__(self):
        self._tool_approval = None

    def _clock_context(self):
        return "# Current local time\nIt is Sunday."

    def respond(self, text, history=(), memory_context=None, working_context=None):
        return BrainResult(text="Backup answer.", route=route_message(text), provider="terminal", model="free")


class FakeSession:
    def __init__(self, error=None):
        self.error, self.messages = error, []

    def ask(self, text):
        self.messages.append(text)
        if self.error:
            raise ClaudeUnavailable(self.error)
        from iris.claude_code.session import Reply
        return Reply("Claude answer.", model="claude-opus-5-5")

    def close(self):
        pass


class BrainTests(unittest.TestCase):
    def test_answers_with_claude_and_includes_the_real_time(self):
        session = FakeSession()
        result = ClaudeBrain(FakeFallback(), session).respond("what's on my plate?")
        self.assertEqual((result.text, result.provider), ("Claude answer.", "claude-code"))
        self.assertIn("It is Sunday.", session.messages[0])
        self.assertTrue(session.messages[0].endswith("what's on my plate?"))

    def test_falls_back_with_a_notice(self):
        brain = ClaudeBrain(FakeFallback(), FakeSession(error="usage limit reached"))
        result = brain.respond("hello")
        self.assertEqual(result.text, FALLBACK_NOTICE + "Backup answer.")
        self.assertEqual(brain.last_error, "usage limit reached")

    def test_runtime_settings_reach_the_fallback_brain(self):
        fallback = FakeFallback()
        brain = ClaudeBrain(fallback, FakeSession())
        brain._tool_approval = "hook"
        self.assertEqual(fallback._tool_approval, "hook")
        self.assertEqual(brain._tool_approval, "hook")


class ApprovalBridgeTests(unittest.TestCase):
    def test_owner_decision_reaches_the_tool_server(self):
        asked = []
        bridge = ApprovalBridge(lambda summary: asked.append(summary) or True)
        self.addCleanup(bridge.close)
        self.assertTrue(ask_owner(bridge.url, bridge.token, "Create task 'call the bank'"))
        self.assertEqual(asked, ["Claude asks to: Create task 'call the bank'"])

    def test_wrong_token_decline_and_errors_are_no(self):
        bridge = ApprovalBridge(lambda summary: False)
        self.addCleanup(bridge.close)
        self.assertFalse(ask_owner(bridge.url, bridge.token, "Delete task"))
        self.assertFalse(ask_owner(bridge.url, "wrong-token", "Delete task"))
        self.assertFalse(ask_owner("http://127.0.0.1:9/approve", bridge.token, "Delete task", timeout=2))

    def test_mcp_server_uses_the_bridge_when_configured(self):
        from iris.mcp_server import IrisTools
        bridge = ApprovalBridge(lambda summary: False)
        self.addCleanup(bridge.close)

        class Spec:
            name = "tasks_create"

        class Plan:
            id = "p1"
            spec = Spec
            arguments = (("title", "Call the bank"), ("notes", ""))
        from iris.mcp_server import describe_change
        self.assertEqual(describe_change(Plan), "Create task (title: 'Call the bank')")
        with patch.dict(os.environ, bridge.environment()):
            self.assertFalse(IrisTools._approval(Plan).approved)
        with patch.dict(os.environ, {"IRIS_APPROVAL_URL": "", "IRIS_APPROVAL_TOKEN": ""}):
            # No IRIS window to ask the owner: refused (Claude Code's prompt is absent in auto modes).
            self.assertFalse(IrisTools._approval(Plan).approved)


class FreeOnlyTests(unittest.TestCase):
    def test_paid_services_are_switched_off_over_saved_settings(self):
        from iris.claude_edition import FREE_ONLY, apply_free_only
        saved = {"IRIS_FISH_API_KEY": "fake-key", "IRIS_STT_PROVIDER": "fish",
                 "IRIS_AUTO_REMINDER_SMS": "true", "IRIS_MODEL": "synthetic:free"}
        environ = {}
        apply_free_only(environ)
        effective = {**saved, **environ}  # local_config.effective_environment order
        self.assertEqual(effective["IRIS_FISH_API_KEY"], "fake-key")  # Fish voice stays (owner's monthly credits)
        self.assertNotIn("IRIS_TTS_PROVIDER", effective)
        self.assertEqual(effective["IRIS_STT_PROVIDER"], "local")
        self.assertEqual(effective["IRIS_WEB_SEARCH"], "false")
        self.assertEqual(effective["IRIS_AUTO_REMINDER_SMS"], "false")
        self.assertEqual(effective["IRIS_MODEL"], "synthetic:free")
        self.assertEqual(set(environ), set(FREE_ONLY))


class LocateTests(unittest.TestCase):
    def test_finds_the_newest_packaged_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp, "Packages", "AnthropicPBC.Claude_x", "LocalCache", "Roaming", "Claude", "claude-code")
            for version in ("2.1.9", "2.1.325"):
                folder = base / version / "abc"
                folder.mkdir(parents=True)
                (folder / "claude.exe").write_text("")
            found = find_claude({"LOCALAPPDATA": tmp, "APPDATA": tmp, "IRIS_CLAUDE_EXE": ""})
            self.assertIn("2.1.325", found)

    def test_explicit_setting_wins(self):
        with tempfile.NamedTemporaryFile(delete=False) as handle:
            path = handle.name
        self.addCleanup(os.unlink, path)
        self.assertEqual(find_claude({"IRIS_CLAUDE_EXE": path}), path)


if __name__ == "__main__":
    unittest.main()
