"""Boundary tests only. All launches/observations are fakes; no live acceptance."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from iris.desktop.runtime import DesktopRuntime
from iris.integrations import notepad_pilot as pilot
from tests import test_brain_engine as fixtures


def simulated_worker(**arguments):
    return {'mode':'simulation','simulated':True,'state':'verified'}


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.exe=self.root/'notepad.exe'
        self.exe.write_bytes(b'not an executable; never launched')
        for patcher in (patch.object(pilot,'executable',return_value=self.exe),
                        patch.object(pilot,'require_classic_host'),
                        patch.object(pilot.tempfile,'gettempdir',return_value=str(self.root))):
            patcher.start();self.addCleanup(patcher.stop)
        brain,self.fast,_=fixtures.BrainEngineTests().make_brain()
        self.app=DesktopRuntime(settings={'IRIS_MODEL':'synthetic',
            'IRIS_PROVIDER_URL':'http://127.0.0.1:9','IRIS_AUTO_ORGANIZE_ENABLED':'false'},
            data_dir=self.root/'data',brain=brain)
        self.addCleanup(self.app.close)

    def command(self,text,approve=True,mode='auto'):
        with patch.object(self.app,'approve',return_value=approve):
            return self.app.chat(text,mode=mode)['reply']

    def plan(self):
        self.command('/notepad enable')
        self.command('/notepad preview '+json.dumps('Hello\n世界'))
        return self.app._notepad_pilot.proposal

    def test_off_preview_enable_and_no_model(self):
        self.assertIn('disabled',self.command('/notepad'))
        self.assertIn('could not',self.command('/notepad preview "hello"'))
        self.assertIn('declined',self.command('/notepad enable',False))
        plan=self.plan()
        self.assertFalse(Path(plan.path).exists())
        self.assertEqual(self.app.action_history.rows(),[])
        self.assertEqual(self.fast.requests,[])
        self.assertIn('automatic',self.command('/notepad enable',mode='council'))

    def test_stale_invalid_and_single_use_denial(self):
        old=self.plan()
        self.command('/notepad preview "replacement"')
        self.assertIn('could not',self.command('/notepad approve '+old.digest()))
        plan=self.app._notepad_pilot.proposal
        with patch.object(pilot,'execute_scratch',side_effect=AssertionError('must not launch')):
            self.assertIn('No verified',self.command('/notepad approve '+plan.digest(),False))
        self.assertIsNone(self.app._notepad_pilot.proposal)
        self.assertIn('could not',self.command('/notepad approve '+plan.digest()))
        self.plan()
        self.command('/notepad preview {"shell":"anything"}')
        self.assertIsNone(self.app._notepad_pilot.proposal)

    def test_cancel_bypasses_turn_lock_and_shutdown(self):
        self.plan()
        self.app.turn_lock.acquire()
        try:self.assertIn('disabled',self.command('/notepad cancel'))
        finally:self.app.turn_lock.release()
        self.assertFalse(self.app._notepad_pilot.enabled)
        self.plan();self.app.close()
        self.assertFalse(self.app._notepad_pilot.enabled)

    def test_late_enable_and_execution_approval_revoked(self):
        self.command('/notepad')
        def revoke(*args,**kwargs):
            self.app._notepad_pilot.disable();return True
        with patch.object(self.app,'approve',side_effect=revoke):
            self.assertIn('declined',self.app.chat('/notepad enable')['reply'])
        plan=self.plan()
        with patch.object(self.app,'approve',side_effect=revoke):
            self.assertIn('No verified',self.app.chat('/notepad approve '+plan.digest())['reply'])
        self.assertFalse(Path(plan.path).exists())

    def test_audit_failure_prevents_execution(self):
        plan=self.plan()
        with patch.object(self.app.action_history,'begin',side_effect=OSError), \
                patch.object(pilot,'execute_scratch',side_effect=AssertionError('must not launch')):
            self.assertIn('No verified',self.command('/notepad approve '+plan.digest()))
        self.assertFalse(Path(plan.path).exists())

    def test_simulation_return_cannot_support_live_claim(self):
        plan=self.plan()
        with patch.object(pilot,'execute_scratch',simulated_worker):
            self.assertIn('No verified',self.command('/notepad approve '+plan.digest()))
        row=self.app.action_history.rows()[0]
        self.assertEqual(row['tool'],'notepad_scratch_real')
        self.assertNotEqual(row['verification'],'verified')

    def fake(self,text):
        calls=[]
        def launch(plan):calls.append(plan);return SimpleNamespace(pid=123)
        return SimpleNamespace(launch=launch,observe=lambda p,plan:
            {'pid':123,'hwnd':456,'edit_hwnd':789,'text':text}),calls

    def test_file_and_native_readback_boundary_fake_only(self):
        plan=pilot.prepare('Hello\n世界')
        backend,calls=self.fake(plan.text)
        result=pilot.run_plan(plan,plan.digest(),backend=backend)
        self.assertEqual(len(calls),1)
        self.assertEqual(Path(plan.path).read_bytes(),plan.text.encode('utf-8-sig'))
        args={k:getattr(plan,k) for k in ('target','text','executable','executable_sha256','path')}
        args['digest']=plan.digest()
        self.assertTrue(pilot.verify_scratch(args,result))
        for key,value in (('mode','simulation'),('simulated',True),('file_sha256','0'*64),
                          ('window_sha256','0'*64),('desktop_observed',1),('identity',{'pid':123})):
            self.assertFalse(pilot.verify_scratch(args,dict(result,**{key:value})))
        with self.assertRaises(FileExistsError):pilot.run_plan(plan,plan.digest(),backend=backend)
        self.assertEqual(len(calls),1)

    def test_mismatch_and_cancel_leave_no_false_success(self):
        plan=pilot.prepare('hello')
        backend,calls=self.fake('wrong')
        result=pilot.run_plan(plan,plan.digest(),backend=backend)
        self.assertEqual(result['state'],'unverified')
        plan=pilot.prepare('cancelled')
        result=pilot.run_plan(plan,plan.digest(),backend=backend,cancelled=lambda:True)
        self.assertEqual(result['state'],'cancelled')
        self.assertFalse(Path(plan.path).exists())
        plan=pilot.prepare('after launch')
        backend,calls=self.fake(plan.text)
        result=pilot.run_plan(plan,plan.digest(),backend=backend,cancelled=lambda:bool(calls))
        self.assertEqual(result['state'],'cancelled')
        self.assertTrue(result['desktop_executed'])
        self.assertTrue(Path(plan.path).exists())

    def test_tamper_digest_executable_target_and_content(self):
        plan=pilot.prepare('hello')
        backend,calls=self.fake('hello')
        for changed in (replace(plan,path=str(self.root/'owner.txt')),
                        replace(plan,target='../owner'),replace(plan,text='\x00'),
                        replace(plan,steps=('run_shell',))):
            with self.assertRaises(ValueError):changed.digest()
        with self.assertRaises(ValueError):pilot.run_plan(plan,'0'*64,backend=backend)
        self.exe.write_bytes(b'changed executable')
        with self.assertRaises(ValueError):pilot.run_plan(plan,plan.digest(),backend=backend)
        self.assertEqual(calls,[])
        self.assertFalse(Path(plan.path).exists())


class NativeBoundaryTests(unittest.TestCase):
    def test_unsupported_host_stops_before_launch(self):
        with patch.object(pilot.os,'name','nt'),patch.object(pilot.sys,'getwindowsversion',
                return_value=SimpleNamespace(build=22631),create=True):
            with self.assertRaises(ValueError):pilot.require_classic_host()

    def test_exited_or_delegated_process_never_enumerates_windows(self):
        adapter=object.__new__(pilot.NativeNotepad)
        with self.assertRaises(ValueError):
            adapter.observe(SimpleNamespace(poll=lambda:0),None)


if __name__=='__main__':unittest.main()
