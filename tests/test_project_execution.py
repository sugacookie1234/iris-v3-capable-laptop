import hashlib
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from tests import test_project_assistant as fixtures
from iris.generalist.project_execution import digest, snapshot, checks, verify_copy


@unittest.skipUnless(os.name == 'nt', 'Windows locked-path writer')
class ProjectExecutionTests(unittest.TestCase):
    setUp = fixtures.ProjectAssistantTests.setUp
    start = fixtures.ProjectAssistantTests.start
    command = fixtures.ProjectAssistantTests.command

    def proposal(self, replacement='{"answer":42}', expected=None):
        (self.root/'sample.json').write_text('{"answer":0}', encoding='utf8')
        self.command('/assist select '+str(self.root))
        response = self.command('/assist inspect sample.json')['reply']
        self.assertIn('observation verified', response)
        source = self.app._project_assistant.report['sources'][0]
        self.command('/assist patch '+json.dumps({'path':'sample.json','base_sha256':source['sha256'],'replacement':replacement}))
        test = {'name':'json-equals','expected':{'answer':42} if expected is None else expected}
        response = self.command('/assist prepare-execution '+json.dumps(test))['reply']
        self.assertIn('PROPOSED',response)
        plan = self.app._project_assistant.execution.proposal
        return '/assist execute '+plan['id']+' '+digest(plan)

    def test_real_copy_edit_test_and_checkpoint_restart(self):
        command = self.proposal()
        reply = self.command(command)['reply']
        self.assertIn('VERIFIED: applied to disposable copy: yes',reply)
        execution = self.app._project_assistant.execution
        output = Path(execution.result.value['output'])/'sample.json'
        self.assertEqual(json.loads(output.read_text()),{'answer':42})
        self.assertEqual(json.loads((self.root/'sample.json').read_text()),{'answer':0})
        saved = execution.checkpoint_id
        self.app.close(); self.start()
        recall = self.command('/assist recall '+saved)['reply']
        self.assertIn('state verified',recall)
        self.assertIn('No authority restored',recall)
        self.assertIsNone(self.app._project_assistant.root)
        self.assertEqual(self.fast.requests,[])

    def test_failed_test_is_failed_task(self):
        reply = self.command(self.proposal('{"answer":7}'))['reply']
        self.assertIn('FAILED:',reply)
        self.assertIn('passed: False',reply)
        self.assertEqual(self.app._project_assistant.execution.result.value['test']['exit_code'],1)

    def test_denial_consumes_proposal(self):
        command = self.proposal()
        self.assertIn('FAILED',self.command(command,False)['reply'])
        self.assertIn('could not be validated',self.command(command)['reply'])
        self.assertEqual(list((self.data/'disposable-projects').iterdir()),[])

    def test_changed_source_and_target_identity_rejected(self):
        command = self.proposal()
        path = self.root/'sample.json';path.write_text('{"answer":1}')
        self.assertIn('FAILED',self.command(command)['reply'])
        self.assertEqual(list((self.data/'disposable-projects').iterdir()),[])

    def test_replaced_source_same_bytes_rejected(self):
        command = self.proposal()
        path=self.root/'sample.json';path.rename(self.root/'old.json')
        path.write_text('{"answer":0}')
        self.assertIn('FAILED',self.command(command)['reply'])

    def test_changed_source_during_approval_rejected(self):
        command=self.proposal()
        def approve(*args,**kwargs):
            (self.root/'sample.json').write_text('{"answer":1}')
            return True
        with patch.object(self.app,'approve',side_effect=approve):reply=self.app.chat(command)['reply']
        self.assertIn('FAILED',reply)

    def test_cancellation_before_approval_no_effects(self):
        command=self.proposal()
        self.app._project_assistant.cancelled=True
        self.assertIn('could not be validated',self.command(command)['reply'])
        self.assertFalse((self.data/'disposable-projects').exists())

    def test_no_duplicate_execution(self):
        command=self.proposal();self.command(command)
        before=list((self.data/'disposable-projects').iterdir())
        self.assertIn('could not be validated',self.command(command)['reply'])
        self.assertEqual(before,list((self.data/'disposable-projects').iterdir()))

    def test_switch_project_invalidates_approval(self):
        command=self.proposal();other=self.root.parent/'other';other.mkdir()
        self.command('/assist select '+str(other))
        self.assertIn('could not be validated',self.command(command)['reply'])

    def test_forged_receipt_result_rejected(self):
        command=self.proposal();execution=self.app._project_assistant.execution
        proposal=json.dumps(execution.proposal)
        self.command(command)
        value=dict(execution.result.value);value['test']=dict(value['test'],passed=False)
        self.assertFalse(verify_copy(str(self.data/'disposable-projects'),{'proposal':proposal},value))

    def test_hardlink_and_traversal_rejected(self):
        path=self.root/'README.md'
        os.link(path,self.root/'linked.md')
        with self.assertRaises(ValueError):snapshot(self.root,'linked.md')
        with self.assertRaises(ValueError):snapshot(self.root,'../outside.json')

    def test_checks_cannot_execute_source_or_shell(self):
        marker=self.root/'unexpected'
        code='__import__("pathlib").Path('+repr(str(marker))+').touch()'
        self.assertTrue(checks(code,{'name':'python-syntax'})['passed'])
        self.assertFalse(marker.exists())
        with self.assertRaises(ValueError):checks('',{'name':'shell','command':'whoami'})
        self.assertFalse(checks('true',{'name':'json-equals','expected':1})['passed'])

    def test_audit_failure_blocks_effects(self):
        command=self.proposal()
        with patch.object(self.app.action_history,'begin',side_effect=OSError):reply=self.command(command)['reply']
        self.assertIn('FAILED',reply)
        self.assertEqual(list((self.data/'disposable-projects').iterdir()),[])

    def test_invalid_preview_clears_old_authority(self):
        command=self.proposal()
        self.command('/assist prepare-execution {"name":"shell"}')
        self.assertIn('could not be validated',self.command(command)['reply'])

    def test_malformed_json_clears_execution(self):
        command=self.proposal()
        self.command('/assist prepare-execution {bad')
        self.assertIn('could not be validated',self.command(command)['reply'])

    def test_interrupted_worker_leaves_uncertain_checkpoint(self):
        command=self.proposal()
        from iris.generalist.project_execution import run_copy
        plan=self.app._project_assistant.execution.proposal
        # Preexisting operation directory models an interrupted previous worker.
        parent=self.data/'disposable-projects';parent.mkdir();(parent/plan['id']).mkdir()
        reply=self.command(command)['reply']
        self.assertIn('FAILED',reply)
        identifier=self.app._project_assistant.execution.checkpoint_id
        self.assertIn('Outcome unknown',self.command('/assist recall '+identifier)['reply'])

    def test_cancel_during_approval_no_worker_effect(self):
        command=self.proposal()
        def approve(*args,**kwargs):
            self.app._project_assistant.cancelled=True
            return True
        with patch.object(self.app,'approve',side_effect=approve):reply=self.app.chat(command)['reply']
        self.assertIn('CANCELLED',reply)
        self.assertEqual(list((self.data/'disposable-projects').iterdir()),[])
