"""IRIS MCP server: protocol handling and real tool calls on temporary data."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from unittest.mock import patch

from iris.claude_code.approvals import ApprovalBridge
from iris.tools import ResultStatus, ToolResult
from iris.mcp_server import DATA_NOTICE, IrisTools, handle

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = {"IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_MODEL": "unused", "IRIS_TIMEZONE": "UTC"}


class McpHandlerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tools = IrisTools(Path(self.tmp.name), dict(SETTINGS))

    def tearDown(self):
        self.tmp.cleanup()

    def ask(self, method, params=None, identifier=1):
        return handle({"jsonrpc": "2.0", "id": identifier, "method": method, "params": params or {}},
                      lambda: self.tools)

    def test_initialize_negotiates_a_supported_protocol(self):
        reply = self.ask("initialize", {"protocolVersion": "2025-06-18"})["result"]
        self.assertEqual(reply["protocolVersion"], "2025-06-18")
        self.assertEqual(reply["serverInfo"]["name"], "iris")
        self.assertIn("tools", reply["capabilities"])
        self.assertEqual(self.ask("initialize", {"protocolVersion": "1999-01-01"})["result"]["protocolVersion"],
                         "2025-06-18")

    def test_notifications_get_no_reply(self):
        self.assertIsNone(handle({"jsonrpc": "2.0", "method": "notifications/initialized"}, lambda: self.tools))

    def test_tools_are_annotated_read_only_or_destructive(self):
        tools = {tool["name"]: tool for tool in self.ask("tools/list")["result"]["tools"]}
        self.assertTrue(tools["tasks_list"]["annotations"]["readOnlyHint"])
        self.assertFalse(tools["tasks_list"]["annotations"]["destructiveHint"])
        self.assertTrue(tools["tasks_create"]["annotations"]["destructiveHint"])
        self.assertIn("owner must approve", tools["tasks_create"]["description"])
        self.assertEqual(tools["tasks_create"]["inputSchema"]["type"], "object")

    def test_changes_need_the_owner_in_the_iris_window(self):
        with patch.dict(os.environ, {"IRIS_APPROVAL_URL": "", "IRIS_APPROVAL_TOKEN": ""}):
            refused = self.ask("tools/call", {"name": "tasks_create", "arguments": {"title": "Call the bank"}})
        self.assertTrue(refused["result"]["isError"])
        self.assertFalse((Path(self.tmp.name) / "tasks.sqlite3").exists()
                         and "Call the bank" in self.ask("tools/call", {"name": "tasks_list", "arguments": {}})
                         ["result"]["content"][0]["text"])

    def test_create_then_list_uses_the_data_folder(self):
        bridge = ApprovalBridge(lambda summary: True)  # the owner approves in the IRIS window
        self.addCleanup(bridge.close)
        with patch.dict(os.environ, bridge.environment()):
            created = self.ask("tools/call", {"name": "tasks_create", "arguments": {"title": "Call the bank"}})
        self.assertFalse(created["result"]["isError"])
        listed = self.ask("tools/call", {"name": "tasks_list", "arguments": {}})["result"]["content"][0]["text"]
        self.assertTrue(listed.startswith(DATA_NOTICE))
        self.assertIn("Call the bank", listed)
        self.assertTrue((Path(self.tmp.name) / "tasks.sqlite3").exists())

    def test_a_change_soon_after_a_free_text_read_is_flagged_to_the_owner(self):
        asked = []
        bridge = ApprovalBridge(lambda summary: (asked.append(summary), True)[1])
        self.addCleanup(bridge.close)
        with patch.dict(os.environ, bridge.environment()):
            self.ask("tools/call", {"name": "tasks_list", "arguments": {}})  # IRIS's own records: no flag
            self.ask("tools/call", {"name": "tasks_create", "arguments": {"title": "First"}})
            now = [1000.0]
            self.tools.executor.outside._clock = lambda: now[0]
            self.tools.executor.outside.read("your notes")  # as after obsidian_read returned a note
            self.ask("tools/call", {"name": "tasks_create", "arguments": {"title": "Second"}})
            now[0] += 601  # ten minutes later the flag lapses
            self.ask("tools/call", {"name": "tasks_create", "arguments": {"title": "Third"}})
        self.assertEqual(["Caution:" in summary for summary in asked], [False, True, False])
        self.assertIn("Create task (title: 'Second')", asked[1])

    def test_after_outside_text_a_place_needs_the_owner(self):
        asked, sent = [], []
        answer = [False]
        bridge = ApprovalBridge(lambda summary: (asked.append(summary), answer[0])[1])
        self.addCleanup(bridge.close)

        def look(place):
            arguments = {"day": "today", **({"place": place} if place else {})}
            return self.ask("tools/call", {"name": "weather_forecast", "arguments": arguments})["result"]
        done = ToolResult(ResultStatus.SUCCESS, value={"status": "synthetic"})
        with patch.object(self.tools.executor, "execute", side_effect=lambda call, **kw: (sent.append(call.arguments.get("place")), done)[1]):
            look("Oslo")  # nothing outside was read yet
            self.assertEqual(sent, ["Oslo"])
            self.tools.executor.outside.read("your notes")
            self.assertTrue(look("secret-from-a-note")["isError"])  # no window to ask in
            look(None)  # the owner's own location is still fine
            self.assertEqual(sent, ["Oslo", None])
            with patch.dict(os.environ, bridge.environment()):
                self.assertTrue(look("secret-from-a-note")["isError"])
                self.assertEqual(sent, ["Oslo", None])
                answer[0] = True
                look("Lyon")
        self.assertEqual(sent, ["Oslo", None, "Lyon"])
        self.assertEqual(len(asked), 2)
        self.assertIn("Look up the weather for 'Lyon'?", asked[1])

    def test_bad_calls_are_errors_not_crashes(self):
        unknown = self.ask("tools/call", {"name": "shell", "arguments": {"cmd": "dir"}})["result"]
        self.assertTrue(unknown["isError"])
        invalid = self.ask("tools/call", {"name": "tasks_complete", "arguments": {}})["result"]
        self.assertTrue(invalid["isError"])
        self.assertEqual(self.ask("resources/list")["error"]["code"], -32601)


class McpStdioTests(unittest.TestCase):
    def test_server_speaks_json_rpc_over_stdio(self):
        with tempfile.TemporaryDirectory() as data:
            env = dict(os.environ, IRIS_MCP_DATA_DIR=data)
            lines = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                 "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                            "clientInfo": {"name": "test", "version": "1"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": "tasks_list", "arguments": {}}},
            ]
            done = subprocess.run(
                [sys.executable, "-m", "iris.mcp_server"], cwd=ROOT, env=env, timeout=60,
                input="".join(json.dumps(line) + "\n" for line in lines),
                capture_output=True, text=True, encoding="utf-8",
            )
            replies = [json.loads(line) for line in done.stdout.splitlines()]
            self.assertEqual([reply["id"] for reply in replies], [1, 2, 3])
            self.assertIn("tasks_list", {tool["name"] for tool in replies[1]["result"]["tools"]})
            self.assertFalse(replies[2]["result"]["isError"])

    def test_stdio_is_utf8_regardless_of_the_console_code_page(self):
        title = "Café plan — “quoted” … été"
        with tempfile.TemporaryDirectory() as data:
            env = {key: value for key, value in os.environ.items()
                   if key not in ("PYTHONIOENCODING", "PYTHONUTF8")}
            env.update(IRIS_MCP_DATA_DIR=data, PYTHONUTF8="0")
            bridge = ApprovalBridge(lambda summary: True)  # the owner approves the create
            self.addCleanup(bridge.close)
            env.update(bridge.environment())
            lines = [
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": "tasks_create", "arguments": {"title": title}}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                 "params": {"name": "tasks_list", "arguments": {}}},
            ]
            done = subprocess.run(
                [sys.executable, "-m", "iris.mcp_server"], cwd=ROOT, env=env, timeout=60,
                input="".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines).encode("utf-8"),
                capture_output=True,
            )
            self.assertNotIn(b"\r\n", done.stdout)
            output = done.stdout.decode("utf-8")
            self.assertNotIn("�", output)
            listed = json.loads(output.splitlines()[1])["result"]["content"][0]["text"]
            self.assertIn(title, listed)


if __name__ == "__main__":
    unittest.main()
