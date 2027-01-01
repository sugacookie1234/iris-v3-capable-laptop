"""The desktop supervisor restarts IRIS after a crash, and never after a deliberate stop."""
from pathlib import Path
import tempfile
import unittest

from iris.desktop.supervisor import MAX_RESTARTS, supervise


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.log = Path(self.temp.name) / "supervisor.log"
        self.clock = Clock()

    def runner(self, *runs):
        """Each run: (exit code, seconds it stayed up)."""
        plan = list(runs)
        self.started = 0

        def run(*_):
            self.started += 1
            code, uptime = plan.pop(0)
            self.clock.now += uptime
            return code
        return run

    def supervise(self, run, locked=lambda: False, environ=None):
        return supervise(run=run, clock=self.clock, sleep=lambda s: None, locked=locked,
                         log_path=self.log, environ=environ or {})

    def test_closing_iris_stops_it(self):
        self.assertEqual(self.supervise(self.runner((0, 3600))), 0)
        self.assertEqual(self.started, 1)
        self.assertFalse(self.log.exists())

    def test_a_crash_after_running_restarts_it(self):
        self.assertEqual(self.supervise(self.runner((3221225477, 7200), (0, 60))), 0)
        self.assertEqual(self.started, 2)
        self.assertIn("action=restart", self.log.read_text(encoding="utf-8"))

    def test_a_start_up_failure_is_not_retried(self):
        self.assertEqual(self.supervise(self.runner((1, 5))), 1)
        self.assertEqual(self.started, 1)
        self.assertIn("failed during start-up", self.log.read_text(encoding="utf-8"))

    def test_repeated_crashes_stop_after_the_limit(self):
        runs = [(1, 120)] * (MAX_RESTARTS + 2)
        self.assertEqual(self.supervise(self.runner(*runs)), 1)
        self.assertEqual(self.started, MAX_RESTARTS + 1)
        self.assertIn("restarts in 30 minutes", self.log.read_text(encoding="utf-8"))

    def test_never_restarts_during_a_lockdown(self):
        self.assertEqual(self.supervise(self.runner((1, 600)), locked=lambda: True), 1)
        self.assertEqual(self.started, 1)
        self.assertIn("security lockdown", self.log.read_text(encoding="utf-8"))

    def test_can_be_turned_off(self):
        self.assertEqual(self.supervise(self.runner((1, 600)), environ={"IRIS_AUTO_RESTART": "0"}), 1)
        self.assertEqual(self.started, 1)

    def test_the_log_holds_only_codes_and_times(self):
        self.supervise(self.runner((7, 600), (0, 1)))
        line = self.log.read_text(encoding="utf-8").strip()
        self.assertRegex(line, r"^\S+ exit=7 uptime=600s action=restart$")


if __name__ == "__main__":
    unittest.main()
