"""How each IRIS run started and ended is recorded truthfully, including runs that were killed."""
import os
from pathlib import Path
import tempfile
import unittest

from iris.desktop.lifecycle import Lifecycle, RESTART_OF, RUN_ID, describe, process_started
from iris.desktop.supervisor import supervise


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.now = 1_800_000_000.0
        self.processes = {os.getpid(): 1_799_999_000.0}
        self.boot = 1_799_000_000.0

    def life(self):
        life = Lifecycle(self.folder, clock=lambda: self.now, alive=self.processes.get, booted=lambda now: self.boot)
        self.addCleanup(life._stop.set)
        return life

    def started(self, **environ):
        life = self.life()
        life.start(environ)
        return life

    def test_normal_run(self):
        life = self.started()
        self.assertEqual(life.runs()[0]['state'], 'started')
        self.assertTrue(life.ready())
        self.assertFalse(life.ready())  # the page loads twice; only the first counts
        life.stopping('quit')
        life.stopped()
        row = life.runs()[0]
        self.assertEqual((row['state'], row['reason']), ('stopped', 'quit'))
        self.assertIn('you chose Quit', describe(row))

    def test_a_vanished_run_is_never_called_a_normal_stop(self):
        old = self.started()
        old.ready()
        self.processes.clear()
        self.now += 3600
        life = self.life()
        self.assertEqual(life.reconcile(), 1)
        row = life.runs()[0]
        self.assertEqual((row['state'], row['reason'], row['ended']), ('ended_unrecorded', 'unknown', None))
        self.assertIn('the cause was not recorded', describe(row))
        self.assertIn('without a normal stop', life.notice())
        self.assertEqual(life.reconcile(), 0)

    def test_a_windows_restart_is_named_only_when_windows_did_restart(self):
        old = self.started()
        old.ready()
        self.processes.clear()
        self.boot = self.now + 600
        self.now += 3600
        life = self.life()
        life.reconcile()
        self.assertEqual(life.runs()[0]['reason'], 'windows_restarted')

    def test_a_reused_process_id_does_not_hide_a_dead_run(self):
        self.started().ready()
        self.processes[os.getpid()] += 500
        life = self.life()
        self.assertEqual(life.reconcile(), 1)

    def test_a_live_run_is_left_alone(self):
        self.started().ready()
        self.assertEqual(self.life().reconcile(), 0)

    def test_stopping_then_killed_keeps_the_reason_but_not_a_normal_stop(self):
        old = self.started()
        old.ready()
        old.stopping('windows_closing')
        self.processes.clear()
        life = self.life()
        life.reconcile()
        self.assertEqual((life.runs()[0]['state'], life.runs()[0]['reason']), ('ended_unrecorded', 'windows_closing'))

    def test_failed_start_and_crash_are_different(self):
        life = self.started()
        life.failed('AttributeError')
        self.assertEqual(life.runs()[0]['state'], 'failed_start')
        self.now += 1
        life = self.started()
        life.ready()
        life.failed('RuntimeError')
        self.assertEqual(life.runs(1)[0]['state'], 'crashed')

    def test_exit_codes(self):
        for code, state in ((1, 'terminated'), (0xC0000005, 'crashed'), (-1073741819, 'crashed')):
            self.now += 1
            life = self.started(**{RUN_ID: f'run{code}'})
            life.ready()
            life.child_exited(f'run{code}', code)
            self.assertEqual(life.runs(1)[0]['state'], state, code)

    def test_exit_code_never_rewrites_what_the_app_said(self):
        life = self.started(**{RUN_ID: 'a'})
        life.ready()
        life.failed('DisplayLost', 'display_lost')
        life.child_exited('a', 3)
        row = life.runs()[0]
        self.assertEqual((row['state'], row['detail'], row['exit_code']), ('crashed', 'DisplayLost', 3))

    def test_supervisor_links_a_restart_to_the_run_it_replaced(self):
        life = self.life()
        codes = [1, 0]
        ticks = iter(range(0, 10_000, 100))

        def run(run_id, restart_of):
            self.now += 100
            app = self.started(**{RUN_ID: run_id, RESTART_OF: restart_of})
            app.ready()
            code = codes.pop(0)
            if code == 0:
                app.stopping('quit')
                app.stopped()
            return code
        self.assertEqual(supervise(run=run, clock=lambda: next(ticks), sleep=lambda s: None, locked=lambda: False,
                                   log_path=self.folder / 's.log', environ={}, lifecycle=life), 0)
        new, old = life.runs(2)
        self.assertEqual((old['state'], old['recovery']), ('terminated', 'restarted automatically'))
        self.assertEqual((new['state'], new['restart_of']), ('stopped', old['id']))

    def test_own_process_start_is_readable(self):
        self.assertIsNotNone(process_started(os.getpid()))
        self.assertIsNone(process_started(0))


if __name__ == '__main__':
    unittest.main()
