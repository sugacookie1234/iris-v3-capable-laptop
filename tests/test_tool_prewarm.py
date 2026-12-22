"""Pre-started tool workers: faster, but still one fresh process per call."""
import os
import time
import unittest
from unittest import mock

from iris.tools import executor as executor_module
from iris.tools.executor import _Spare


def _pid() -> int:
    return os.getpid()


class SpareWorkerTests(unittest.TestCase):
    def setUp(self):
        self.spare = _Spare()
        self.spare._active = True
        self.spare.CAPACITY = 1
        self.addCleanup(self.spare.discard_all)

    def wait_ready(self):
        deadline = time.monotonic() + 20
        while not isinstance(self.spare._current, tuple) or self.spare._starting:
            self.assertLess(time.monotonic(), deadline, "spare worker never started")
            time.sleep(0.05)

    def run_once(self, taken):
        process, jobs, receiver = taken
        jobs.send((_pid, {}))
        jobs.close()
        self.assertTrue(receiver.poll(10))
        import json
        value = json.loads(receiver.recv_bytes())["value"]
        process.join(timeout=5)
        receiver.close()
        return value, process

    def test_each_spare_runs_one_call_then_exits(self):
        self.spare.refill()
        self.wait_ready()
        first, process = self.run_once(self.spare.take())
        self.assertFalse(process.is_alive())             # single use
        self.spare.refill()
        self.wait_ready()
        second, _ = self.run_once(self.spare.take())
        self.assertNotEqual(first, second)                # never the same process twice
        self.assertNotEqual(first, os.getpid())

    def test_a_spare_from_older_settings_is_discarded(self):
        self.spare.refill()
        self.wait_ready()
        process = self.spare._current[0]
        with mock.patch.dict(os.environ, {"IRIS_TEST_CHANGED": "1"}):
            self.assertIsNone(self.spare.take())
        process.join(timeout=5)
        self.assertFalse(process.is_alive())

    def test_nothing_ready_means_start_on_demand(self):
        self.assertIsNone(self.spare.take())
        self.spare._current = "starting"
        self.assertIsNone(self.spare.take())
        self.spare._current = None

    def test_up_to_capacity_workers_are_kept_ready(self):
        self.spare.CAPACITY = 3
        self.spare.refill()
        self.wait_ready()
        taken = [self.spare.take() for _ in range(3)]
        self.assertTrue(all(taken))
        self.assertEqual(len({t[0].pid for t in taken}), 3)
        self.assertIsNone(self.spare.take())
        for process, jobs, receiver in taken:
            for connection in (jobs, receiver):
                connection.close()
            process.terminate()
            process.join(timeout=5)

    def test_can_be_turned_off(self):
        with mock.patch.dict(os.environ, {"IRIS_TOOL_PREWARM": "0"}):
            self.assertFalse(self.spare.enabled())
        self.assertFalse(_Spare().enabled())  # off unless the desktop app activates it
        self.assertFalse(executor_module._SPARE.enabled())


if __name__ == "__main__":
    unittest.main()
