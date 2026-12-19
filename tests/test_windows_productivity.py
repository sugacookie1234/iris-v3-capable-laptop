"""Controlled adapters/temporary files only. No real desktop acceptance."""
from dataclasses import asdict,replace
import json
import os
from pathlib import Path
import tempfile
import shutil
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from iris.desktop.runtime import DesktopRuntime
from iris.integrations import windows_productivity as p
from iris.integrations.ui_automation import SimulatedAutomation,WindowsAutomation,UnsupportedTarget
from tests import test_brain_engine as fixtures


class ObservedFixture(SimulatedAutomation):
    """Controlled real-adapter contract fixture, NOT a live Windows observation."""
    mode='real'


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        patcher=patch.object(p.tempfile,'gettempdir',return_value=self.temp.name)
        patcher.start();self.addCleanup(patcher.stop)
        self.token=uuid4().hex
    def plan(self,operation,payload):return p.ProductivityPlan(uuid4().hex,operation,self.token,json.dumps(payload))
    def run_plan(self,plan,backend=None,cancelled=lambda:False):
        return p.execute_plan(plan,plan.fingerprint(),backend or ObservedFixture(),cancelled)
    def verify(self,plan,result):return p.verify_windows({'plan_json':json.dumps(asdict(plan)),'approved_digest':plan.fingerprint()},result)
    def workspace(self):
        plan=self.plan('workspace',{'text':'# Readme\nTODO: replace me.','source':'','source_sha256':''})
        result=self.run_plan(plan);self.assertTrue(self.verify(plan,result));return p.workspace_path(self.token)

    def test_three_connected_workflows_with_controlled_adapter(self):
        root=self.workspace()
        explorer=self.plan('explorer',{'path':'.','previous':None})
        opened=self.run_plan(explorer);self.assertTrue(self.verify(explorer,opened))
        nav=self.plan('explorer',{'path':'docs','previous':{k:opened['evidence'][k] for k in ('identity','path')}})
        self.assertTrue(self.verify(nav,self.run_plan(nav)))
        find=self.plan('find',{'name':'README.md'})
        found=self.run_plan(find);self.assertTrue(self.verify(find,found));self.assertEqual(len(found['evidence']['matches']),1)
        path=root/(self.token+'-README.md');before=p.snapshot(path)
        note=self.plan('note',{'path':path.name,'before':before,'after':'# Readme\nDONE: replace me.',
            'find':'TODO','replacement':'DONE','new_workspace':False})
        result=self.run_plan(note);self.assertTrue(self.verify(note,result))
        self.assertEqual(path.read_text(),'# Readme\nDONE: replace me.')
        self.assertEqual(self.run_plan(note)['state'],'failed') # stale original snapshot, no retry
        calc=self.plan('calculate',{'expression':'125 times 48'})
        result=self.run_plan(calc);self.assertTrue(self.verify(calc,result));self.assertEqual(result['evidence']['expected'],'6000')

    def test_offline_simulation_never_verifies_real_completion(self):
        for operation,payload in (('workspace',{'text':'demo','source':'','source_sha256':''}),
                                  ('calculate',{'expression':'125*48'})):
            plan=self.plan(operation,payload);result=self.run_plan(plan,SimulatedAutomation())
            self.assertEqual(result['mode'],'simulation');self.assertEqual(result['state'],'simulated')
            self.assertFalse(self.verify(plan,result))

    def test_deterministic_expression_bounds_and_no_eval(self):
        self.assertEqual(p.arithmetic('999999 times 999999')['expected'],'999998000001')
        self.assertEqual(p.arithmetic('1 divided by 4')['expected'],'0.25')
        self.assertEqual(p.arithmetic('1 minus 2')['expected'],'-1')
        for value in ('1/0','1/3','__import__("os")','1+2+3','-2*3','1000000+1','1e9*2'):
            with self.subTest(value=value),self.assertRaises(ValueError):p.arithmetic(value)
        self.assertEqual(p.display_number('Display is 6,000'),6000)
        with self.assertRaises(ValueError):p.display_number('Display is 6.000,00')

    def test_stale_files_changed_display_and_false_steps_rejected(self):
        self.workspace()
        calc=self.plan('calculate',{'expression':'125*48'})
        adapter=ObservedFixture();adapter.calculate=lambda *a:{'display':'Display is 7','invoked':['fake']}
        result=self.run_plan(calc,adapter);self.assertNotEqual(result['state'],'verified');self.assertFalse(self.verify(calc,result))
        valid=self.run_plan(calc);valid['steps'].pop();self.assertFalse(self.verify(calc,valid))
        valid=self.run_plan(calc);valid['plan_digest']='0'*64;self.assertFalse(self.verify(calc,valid))

    def test_cancel_and_application_closure_leave_honest_partial_outcome(self):
        root=self.workspace();path=root/(self.token+'-note.txt')
        plan=self.plan('note',{'path':path.name,'before':None,'after':'hello','find':'','replacement':'hello','new_workspace':False})
        result=self.run_plan(plan,cancelled=lambda:True);self.assertEqual(result['state'],'cancelled');self.assertFalse(path.exists())
        class Closed(ObservedFixture):
            def document(self,*args):raise UnsupportedTarget('closed')
        result=self.run_plan(plan,Closed());self.assertEqual(result['state'],'partial');self.assertTrue(path.exists())
        self.assertFalse(self.verify(plan,result))

    def test_workspace_traversal_owner_paths_and_ambiguous_selection_rejected(self):
        for value in ('../owner.txt','C:/owner.txt','docs/../../secret.txt','a.ps1','a.txt:stream','\\server\\share'):
            with self.subTest(value=value),self.assertRaises(ValueError):p.relative_path(value)
        root=self.workspace()
        outside=Path(self.temp.name)/'outside.txt';outside.write_text('outside fixture')
        linked=root/(self.token+'-linked.txt');os.link(outside,linked)
        with self.assertRaises(ValueError):p.snapshot(linked)
        self.assertEqual(outside.read_text(),'outside fixture')
        with self.assertRaises(ValueError):self.plan('note',{'path':'owner.txt','before':None,'after':'x','find':'','replacement':'x','new_workspace':False}).fingerprint()
        with self.assertRaises(ValueError):self.plan('note',{'path':self.token+'-note.txt','before':{'text':'xx'},'after':'yx','find':'x','replacement':'y','new_workspace':False}).fingerprint()
        with self.assertRaises(ValueError):self.run_plan(replace(self.plan('calculate',{'expression':'1+2'}),operation='shell'))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        brain,self.fast,_=fixtures.BrainEngineTests().make_brain()
        self.app=DesktopRuntime(settings={'IRIS_MODEL':'synthetic','IRIS_PROVIDER_URL':'http://127.0.0.1:9','IRIS_AUTO_ORGANIZE_ENABLED':'false'},data_dir=Path(self.temp.name)/'data',brain=brain)
        self.addCleanup(self.app.close)
    def chat(self,text,approve=False,mode='auto'):
        with patch.object(self.app,'approve',return_value=approve):return self.app.chat(text,mode=mode)
    def test_natural_commands_preview_and_review_buttons_without_provider(self):
        result=self.chat('Calculate 125 times 48.')
        self.assertIn('6000',json.dumps(p.arithmetic('125*48')))
        self.assertEqual(result['route'],'LOCAL');self.assertEqual(len(result['windows_next']),1)
        self.assertIn('confirm',result['windows_next'][0]['command'])
        self.assertEqual(self.fast.requests,[]);self.assertEqual(self.app.action_history.rows(),[])
        self.assertIn('What would',self.chat('Open Notepad and write this down.')['reply'])
        result=self.chat('Hello from a note.');self.assertIn('Hello from a note.',result['reply'])
        self.assertIn('could not',self.chat('Open my project folder.')['reply'])
        self.assertIn('could not',self.chat('Find the README in this project.')['reply'])
    def test_denial_stale_preview_shutdown_and_cancellation(self):
        first=self.chat('Calculate 125 times 48.')['windows_next'][0]['command']
        second=self.chat('Calculate 2 plus 3.')['windows_next'][0]['command']
        self.assertIn('could not',self.chat(first)['reply'])
        # An invalid/stale attempt discards the pending plan rather than retaining authority.
        second=self.chat('Calculate 2 plus 3.')['windows_next'][0]['command']
        with patch.object(p,'execute_windows',side_effect=AssertionError('no live launch')):
            result=self.chat(second)
        self.assertIn('Not verified',result['reply']);self.assertIn('could not',self.chat(second)['reply'])
        self.app.turn_lock.acquire()
        try:self.assertIn('Cancellation',self.chat('Cancel the current operation.')['reply'])
        finally:self.app.turn_lock.release()
        self.chat('Calculate 1+2');self.app.close();self.assertIsNone(self.app._windows_productivity.pending)
    def test_council_does_not_receive_workflow_content(self):
        result=self.chat('Calculate 125 times 48.',mode='council')
        self.assertIn('automatic mode',result['reply']);self.assertEqual(self.fast.requests,[])
    def test_audit_failure_and_late_approval_block_effects(self):
        command=self.chat('Calculate 125 times 48.')['windows_next'][0]['command']
        with patch.object(self.app.action_history,'begin',side_effect=OSError):
            self.assertIn('Not verified',self.chat(command,True)['reply'])
        command=self.chat('Calculate 125 times 48.')['windows_next'][0]['command']
        def cancel(*a,**k):self.app._windows_productivity.cancel();return True
        with patch.object(self.app,'approve',side_effect=cancel):self.assertIn('Not verified',self.app.chat(command)['reply'])
    def test_simulated_worker_receipt_is_never_live_success(self):
        command=self.chat('Calculate 125 times 48.')['windows_next'][0]['command']
        with patch.object(p,'execute_windows',p.simulate_windows):result=self.chat(command,True)
        self.assertIn('Not verified',result['reply'])
        self.assertNotEqual(self.app.action_history.rows()[0]['verification'],'verified')
        self.assertIn('Not verified',self.chat('What did you just do?')['reply'])

    def test_real_file_copy_approval_receipts_and_restart_history_no_desktop(self):
        from iris.generalist.project_assistant import ProjectAssistant
        source=Path(self.temp.name)/'source';source.mkdir();(source/'README.md').write_text('# Fixture\nTODO: review.')
        self.app._project_assistant=ProjectAssistant(self.app)
        self.app._project_assistant.root=source
        preview=self.chat('/windows project',True)
        self.assertIn('windows_next',preview)
        token=self.app._windows_productivity.pending.workspace;root=p.workspace_path(token)
        def cleanup():
            if root.exists():
                assert root.resolve().parent==Path(tempfile.gettempdir()).resolve()
                assert root.name=='iris-productivity-'+token
                shutil.rmtree(root)
        self.addCleanup(cleanup)
        result=self.chat(preview['windows_next'][0]['command'],True)
        self.assertIn('Verified at observation time',result['reply'])
        self.assertEqual((source/'README.md').read_text(),'# Fixture\nTODO: review.')
        self.assertEqual(self.app._windows_productivity.workspace,token)
        find=self.chat('Find the README in this project.')
        result=self.chat(find['windows_next'][0]['command'],True)
        self.assertIn('Verified file metadata',result['reply'])
        history=self.app.action_history.rows()
        self.assertEqual(history[0]['verification'],'verified')
        self.assertIn('result_sha256',history[0]['components'])
        restarted=p.ProductivitySession(self.app)
        self.assertIsNone(restarted.workspace)
        self.assertIn('Historical receipt',restarted.status()['reply'])


class AdapterTests(unittest.TestCase):
    def test_existing_calculator_is_never_cleared(self):
        backend=WindowsAutomation()
        for discovered in ({'windows':[{'identity':{}}]}, {'windows':[],'running':[42]}):
            with patch.object(backend,'call',return_value=discovered),patch.object(backend,'launch') as launch:
                with self.assertRaises(UnsupportedTarget):backend.open_calculator()
                launch.assert_not_called()
    def test_stale_selection_never_reaches_native_input(self):
        backend=WindowsAutomation()
        with patch.object(backend,'call',return_value={'selected':'wrong'}),patch('ctypes.WinDLL') as native:
            with self.assertRaises(UnsupportedTarget):backend.replace({},Path('x'),'before','before','after')
            native.assert_not_called()
    def test_explorer_requires_exact_new_location(self):
        backend=WindowsAutomation();row={'identity':{'hwnd':1},'path':'C:/wrong'}
        with patch.object(backend,'call',return_value={'windows':[row]}),patch.object(backend,'launch'),patch('time.sleep'):
            with self.assertRaises(UnsupportedTarget):backend.explorer(Path('C:/approved'))


if __name__=='__main__':unittest.main()
