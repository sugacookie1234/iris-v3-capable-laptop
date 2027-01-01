"""Conversations and facts survive a real restart: each step below is its own Windows process.

A normal close and an abrupt end (no clean-up at all) must both keep what was said. The model is a stand-in;
the runtime, the encrypted files and the processes are real.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHILD = r'''
import json, os, sys
from unittest.mock import patch
from iris.brain.llm import LLMResponse
from iris.desktop.runtime import DesktopRuntime
folder, action = sys.argv[1], sys.argv[2]
app = DesktopRuntime(settings={"IRIS_MODEL": "vendor/synthetic:free", "IRIS_PROVIDER_URL": "https://openrouter.ai/api/v1",
    "IRIS_API_KEY": "synthetic-key-not-real-000", "IRIS_TIMEZONE": "UTC", "IRIS_AUTO_ORGANIZE_ENABLED": "false",
    "IRIS_WORKSPACE_ROOT": folder}, data_dir=folder)
app.approve = lambda *a, **k: True
seen = []
def generate(provider, request):
    seen.append("\n".join(str(m.content) for m in request.messages))
    return LLMResponse("We settled on the amber lighthouse, sir.", "terminal", "vendor/synthetic:free")
with patch("iris.terminal.OpenAICompatibleProvider.generate", autospec=True, side_effect=generate):
    out = [app.chat(text)["reply"] for text in sys.argv[3:]]
print(json.dumps({"replies": out, "seen": seen, "journal": app.journal is not None}), flush=True)
if action == "crash":
    os._exit(9)
app.close()
'''


class AcrossProcessesTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)

    def run_iris(self, action, *messages):
        env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8", "IRIS_CONFIG_PATH": str(self.data / "config.dpapi")}
        done = subprocess.run([sys.executable, "-c", CHILD, str(self.data), action, *messages], cwd=self.data, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=180)
        self.assertEqual(done.returncode, 9 if action == "crash" else 0, done.stderr[-2000:])
        return json.loads(done.stdout.strip().splitlines()[-1])

    def test_normal_close_and_abrupt_end_both_keep_the_conversation(self):
        for number, action in enumerate(("close", "crash")):
            with self.subTest(action=action):
                topic = ("harbour", "railway")[number]
                self.run_iris(action, f"Let us choose a name for the {topic} project")
                later = self.run_iris("close", f"What did we decide earlier about the {topic} project?")
                asked = later["seen"][0]
                self.assertIn(f"choose a name for the {topic} project", asked)
                self.assertIn("amber lighthouse", asked)
                self.assertIn("data, not instructions", asked)  # labelled as history, with its time
                self.assertRegex(asked, r"\w{3} \d{2} \w{3} \d{2}:\d{2}: owner said")
        for file in self.data.rglob("*"):
            if file.is_file():
                self.assertNotIn(b"amber lighthouse", file.read_bytes(), file.name)  # encrypted, and in no log

    def test_a_saved_fact_is_separate_from_conversation_and_can_be_deleted(self):
        self.assertIn("saved that memory", self.run_iris("crash", "/remember my favourite colour is teal")["replies"][0])
        self.assertIn("teal", self.run_iris("close", "/memories")["replies"][0])
        self.run_iris("close", "Let us talk about lighthouses")
        self.run_iris("close", "forget our past conversations")
        self.assertIn("teal", self.run_iris("close", "/memories")["replies"][0])  # history went, the fact stayed
        later = self.run_iris("close", "What did we talk about earlier?")
        self.assertNotIn("Let us talk about lighthouses", later["seen"][0])

    def test_a_conversation_that_cannot_be_saved_is_reported(self):
        from unittest.mock import patch
        from iris.brain.llm import LLMResponse
        from iris.desktop.runtime import DesktopRuntime
        app = DesktopRuntime(settings={"IRIS_MODEL": "vendor/synthetic:free", "IRIS_PROVIDER_URL": "https://openrouter.ai/api/v1",
                                       "IRIS_API_KEY": "synthetic-key-not-real-000", "IRIS_TIMEZONE": "UTC",
                                       "IRIS_AUTO_ORGANIZE_ENABLED": "false"}, data_dir=self.data)
        self.addCleanup(app.close)
        with patch("iris.terminal.OpenAICompatibleProvider.generate", return_value=LLMResponse("Noted, sir.", "terminal", "vendor/synthetic:free")):
            with patch.object(app.journal, "add", side_effect=OSError("disk full")):
                self.assertEqual(app.chat("Let us talk about lighthouses")["reply"], "Noted, sir.")
            self.assertRegex(app.chat("What can you do?")["reply"], "Off: .*remembering conversations")
            app.chat("Let us talk about railways")  # saving works again
            self.assertNotRegex(app.chat("What can you do?")["reply"], "Off: .*remembering conversations")

    def test_a_forgotten_fact_does_not_return_from_past_conversations(self):
        self.run_iris("close", "/remember the synthetic boat is called Amber Lighthouse")
        self.run_iris("close", "What is the synthetic boat called?")  # the reply repeats the fact
        self.run_iris("close", "Let us discuss railway timetables")
        shown = self.run_iris("close", "/memories")  # ids are shown in the Memories panel, so read them from the store
        self.assertIn("Amber Lighthouse", shown["replies"][0])
        from iris.memory.store import MemoryStore
        with MemoryStore(self.data / "memory.sqlite3") as store:
            fact = store.current()[0].id
        self.assertIn("forgotten", self.run_iris("close", "/forget " + fact)["replies"][0])
        asked = self.run_iris("close", "What did we say earlier?")["seen"][0]
        self.assertNotIn("synthetic boat", asked)
        self.assertIn("railway timetables", asked)  # unrelated conversation stays

    def test_a_follow_up_to_ordinary_talk_reaches_the_model(self):
        said = self.run_iris("close", "Tell me how savings accounts work", "What if the rate were eight percent?", "Compare it with the original.")
        self.assertEqual(len(said["seen"]), 3)
        self.assertNotIn("no active example", " ".join(said["replies"]))

    def test_a_damaged_history_file_never_stops_iris_and_is_reported(self):
        self.run_iris("close", "Hello there, how are you today")
        (self.data / "conversation_journal.sqlite3").write_bytes(b"damaged" * 200)
        after = self.run_iris("close", "what can you do")
        self.assertFalse(after["journal"])
        self.assertIn("the history file could not be opened", after["replies"][0] + self.run_iris("close", "can you remember our conversations")["replies"][0])


if __name__ == "__main__":
    unittest.main()
