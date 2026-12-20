"""Task/goal search: when exact words match nothing, the whole short list is returned to judge."""
from pathlib import Path
import tempfile
import unittest

from iris.goals.store import GoalStore
from iris.goals.tools import register_goals
from iris.tasks.store import TaskStore
from iris.tasks.tools import register_tasks
from iris.tools import AuthorityContext, RequestOrigin, ToolCall, ToolExecutor, ToolRegistry


class ListFallbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        with TaskStore(root / "tasks.sqlite3") as store:
            store.create(title="Book garage for winter tyres")
            store.create(title="Pay internet bill")
        with GoalStore(root / "goals.sqlite3") as goals:
            goals.create("Learn Godot")
        registry = register_goals(register_tasks(ToolRegistry(), root / "tasks.sqlite3"), root / "goals.sqlite3")
        self.executor = ToolExecutor(registry)

    def run_tool(self, name, arguments):
        result = self.executor.execute(ToolCall(name, arguments, RequestOrigin.USER), authority=AuthorityContext(
            True, frozenset({"tasks.read", "goals.read"})))
        self.assertIsNone(result.failure)
        return result.value

    def test_exact_match_keeps_the_plain_list(self):
        value = self.run_tool("tasks_list", {"query": "garage"})
        self.assertEqual([task["title"] for task in value], ["Book garage for winter tyres"])

    def test_no_exact_match_returns_everything_with_a_note(self):
        value = self.run_tool("tasks_list", {"query": "car"})
        self.assertEqual(value["exact_matches"], [])
        self.assertEqual(len(value["all_tasks"]), 2)
        self.assertIn("No task contains the words 'car'", value["note"])

    def test_no_query_lists_everything(self):
        self.assertEqual(len(self.run_tool("tasks_list", {})), 2)

    def test_goals_use_the_same_rule(self):
        self.assertEqual([g["title"] for g in self.run_tool("goals_list", {"query": "godot"})], ["Learn Godot"])
        value = self.run_tool("goals_list", {"query": "game development"})
        self.assertEqual([g["title"] for g in value["all_goals"]], ["Learn Godot"])


if __name__ == "__main__":
    unittest.main()
