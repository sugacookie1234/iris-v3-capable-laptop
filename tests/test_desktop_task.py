import tempfile
import threading
import unittest
from pathlib import Path

from iris.desktop.action_history import ActionHistory
from iris.desktop.desktop_task import STEP_RECEIPT, DesktopTask, plan_steps


class PlanTests(unittest.TestCase):
    def test_steps_are_split_on_then_commas_and_and(self):
        self.assertEqual(plan_steps("Open Moodle, then open my lab report and set volume to 30"),
                         ["Open Moodle", "open my lab report", "set volume to 30"])
        self.assertEqual(plan_steps("iris please open outlook; mute"), ["open outlook", "mute"])

    def test_a_shared_verb_carries_over(self):
        self.assertEqual(plan_steps("open Moodle, Outlook and Spotify"),
                         ["open Moodle", "open Outlook", "open Spotify"])

    def test_single_commands_and_chat_are_not_tasks(self):
        for text in ("open Moodle", "What's on tomorrow, and what's due?", "open Moodle and tell me a joke",
                     "send an email to Sam, then open Outlook", "open a; open b; open c; open d; open e; open f; open g",
                     "open Moodle\nthen delete my files"):
            self.assertIsNone(plan_steps(text), text)


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.history = ActionHistory(Path(self.tmp.name) / "history.sqlite3")
        self.ran, self.asked = [], []

    def tearDown(self):
        self.tmp.cleanup()

    def task(self, confirm=True, handle=None):
        def default(step):
            self.ran.append(step)
            return {"reply": f"Opened {step[5:]}."}
        return DesktopTask(handle or default, lambda summary: (self.asked.append(summary), confirm)[1],
                           history=self.history)

    def receipts(self):
        return [row for row in self.history.rows() if row["tool"] == STEP_RECEIPT]

    def test_plan_is_shown_and_asked_before_anything_runs(self):
        reply = self.task(confirm=False).run("open Moodle then mute")
        self.assertEqual(self.ran, [])
        self.assertIn("1. Open Moodle\n2. Mute", self.asked[0])
        self.assertIn("Nothing was run", reply["reply"])
        self.assertEqual(self.receipts(), [])

    def test_a_plan_that_only_opens_things_starts_without_asking(self):
        self.task(confirm=False).run("open Moodle and then launch Outlook")
        self.assertEqual(self.ran, ["open Moodle", "launch Outlook"])
        self.assertEqual(self.asked, [])

    def test_one_step_that_is_not_an_open_brings_the_question_back(self):
        for text in ("open Moodle then set volume to 30", "open Moodle, then find my essay", "mute then open Moodle"):
            self.task(confirm=False).run(text)
        self.assertEqual((self.ran, len(self.asked)), ([], 3))

    def test_each_step_runs_in_order_and_is_logged(self):
        reply = self.task().run("open Moodle, then open Outlook")
        self.assertEqual(self.ran, ["open Moodle", "open Outlook"])
        self.assertEqual(reply["spoken_reply"], "All 2 steps done, sir.")
        rows = self.receipts()
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["outcome"] == "returned" and row["approval"] == "approved" for row in rows))
        self.assertNotIn("Moodle", repr(rows))  # the owner's words never reach the history database

    def test_stop_prevents_every_later_step(self):
        task = None

        def handle(step):
            self.ran.append(step)
            task.stop()  # the owner says stop while the first step runs
            return {"reply": "Opened it."}
        task = self.task(handle=handle)
        reply = task.run("open Moodle, open Outlook, then mute")
        self.assertEqual(self.ran, ["open Moodle"])
        self.assertIn("Stopped, sir. 1 of 3", reply["spoken_reply"])
        self.assertEqual([row["outcome"] for row in reversed(self.receipts())],
                         ["returned", "interrupted", "interrupted"])
        self.assertFalse(task.running)

    def test_a_failed_or_declined_step_is_reported_and_the_rest_continue(self):
        def handle(step):
            self.ran.append(step)
            if "Outlook" in step:
                return {"reply": "Approval declined; nothing was opened."}
            if "Nope" in step:
                raise OSError("native detail C:\\secret")
            return {"reply": "Opened."}
        reply = self.task(handle=handle).run("open Moodle, open Outlook, open Nope then mute")
        self.assertEqual(len(self.ran), 4)
        self.assertIn("2 of 4 steps done", reply["spoken_reply"])
        self.assertNotIn("secret", reply["reply"])
        self.assertEqual(sorted(row["outcome"] for row in self.receipts()),
                         ["failed", "failed", "returned", "returned"])

    def test_stop_from_another_thread_is_checked_before_each_step(self):
        started, release = threading.Event(), threading.Event()

        def handle(step):
            self.ran.append(step)
            started.set()
            release.wait(5)
            return {"reply": "Opened."}
        task = self.task(handle=handle)
        worker = threading.Thread(target=task.run, args=("open Moodle then open Outlook",))
        worker.start()
        started.wait(5)
        self.assertTrue(task.stop())
        release.set()
        worker.join(5)
        self.assertEqual(self.ran, ["open Moodle"])


if __name__ == "__main__":
    unittest.main()
