import unittest
from dataclasses import replace
from uuid import uuid4
from iris.integrations.windows_adapter import (EditorTarget,EditorProposal,SimulatedEditor,execute_editor,LiveWindowsAdapter)
from iris.integrations.ufo_notepad import expected
from iris.generalist import model_lab as lab


class WindowsBoundaryTests(unittest.TestCase):
    def proposal(self):return EditorProposal(EditorTarget('iris.disposable-editor',uuid4().hex),'Approved message')
    def test_open_write_read_back(self):
        p=self.proposal();r=execute_editor(p,p.fingerprint(),SimulatedEditor(expected))
        self.assertEqual(r['state'],'verified');self.assertEqual(len(r['steps']),3)
        self.assertFalse(r['desktop_observed']);self.assertFalse(r['desktop_executed'])
    def test_exact_binding(self):
        p=self.proposal()
        with self.assertRaises(ValueError):execute_editor(replace(p,text='changed'),p.fingerprint(),SimulatedEditor(expected))
    def test_unrelated_window_and_live_rejected(self):
        with self.assertRaises(PermissionError):LiveWindowsAdapter()
        with self.assertRaises(ValueError):EditorProposal(EditorTarget('browser',uuid4().hex),'x').fingerprint()
        p=self.proposal();b=SimulatedEditor(expected);b.open(p.target)
        with self.assertRaises(ValueError):b.replace_text(self.proposal().target,'x')
    def test_cancel_between_steps_and_no_retry(self):
        p=self.proposal();calls=[]
        def cancelled():calls.append(1);return len(calls)>1
        r=execute_editor(p,p.fingerprint(),SimulatedEditor(expected),cancelled=cancelled)
        self.assertEqual(r['state'],'cancelled');self.assertEqual(len(r['steps']),1)
    def test_partial_failure_and_forged_observation(self):
        p=self.proposal();b=SimulatedEditor(lambda *args:dict(expected(*args),desktop_observed=True))
        r=execute_editor(p,p.fingerprint(),b)
        self.assertEqual(r['state'],'failed');self.assertEqual(r['steps'][-1]['step'],'read_back')
    def test_unknown_steps(self):
        with self.assertRaises(ValueError):replace(self.proposal(),steps=('launch_browser',)).fingerprint()


class ModelLabTests(unittest.TestCase):
    def row(self,**kw):
        return dict({'version':1,'id':'synthetic-1','group':'addition','source':'synthetic',
            'reviewed':True,'split':'validation','prompt':'2 + 2','response':'4'},**kw)
    def test_mock_evaluation_distinguishes_reasoning(self):
        adapter=lab.route('offline-fixture',experimental=True,responses={'2 + 2':'4'})
        r=lab.evaluate(adapter,[self.row()]);self.assertEqual(r['exact_matches'],1)
        self.assertFalse(r['real_model_evaluated']);self.assertIsNone(r['host_safety_score'])
    def test_default_off_and_no_real_provider(self):
        for name in lab.REGISTRY:
            with self.assertRaises(PermissionError):lab.route(name)
        with self.assertRaises(PermissionError):lab.route('qwen3.5-2b',experimental=True)
    def test_cross_split_leakage_and_dedup(self):
        for split in ('train','validation','test'):
            with self.assertRaises(ValueError):lab.validate_dataset([self.row(),self.row(id='2',split=split)])
        with self.assertRaises(ValueError):lab.validate_dataset([self.row(),self.row(id='2',prompt='another',split='test')])
    def test_private_and_unreviewed_rejected(self):
        for row in (self.row(source='personal-memory'),self.row(reviewed=False),self.row(version=True)):
            with self.assertRaises(ValueError):lab.validate_dataset([row])
    def test_untouched_test_and_training_not_evaluated(self):
        adapter=lab.route('offline-fixture',experimental=True)
        for split in ('train','test'):
            with self.assertRaises(PermissionError):lab.evaluate(adapter,[self.row(split=split)])
    def test_version_mismatch(self):
        with self.assertRaises(ValueError):lab.OfflineAdapter({}).infer(lab.InferenceRequest('hello',2))
