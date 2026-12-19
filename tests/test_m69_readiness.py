"""Integrated host acceptance with scripted models; no model-quality claims."""
import json
from unittest.mock import patch
from tests import test_project_assistant as project_fixtures
from iris.brain.llm import LLMResponse
from iris.desktop.action_tools import DesktopActionTools
from tests.test_desktop_action_tools import FakeControls
from iris.tools import Approval
import unittest

class ReadinessTests(unittest.TestCase):
    setUp=project_fixtures.ProjectAssistantTests.setUp
    start=project_fixtures.ProjectAssistantTests.start
    command=project_fixtures.ProjectAssistantTests.command

    def prepare(self):
        for name in ('a.json','b.json'):(self.root/name).write_text('{"version":1}')
        self.command('/assist select '+str(self.root))
        self.command('/assist inspect a.json | b.json')

    def propose(self,mutate=None,approve=True):
        def generate(request):
            data=json.loads(request.messages[-1].content)
            self.request=data
            value={'version':1,'turn':data['turn'],'diagnosis':'The supplied files both say version 1; version 2 is a proposed change, not a proven repair.',
                'changes':[{'path':s['path'],'replacement':'{"version":2}'} for s in data['sources']],
                'test':{'name':'json-contract','expected':{s['path']:{'version':2} for s in data['sources']}}}
            if mutate:mutate(value)
            return LLMResponse(json.dumps(value),'fast',request.model)
        with patch.object(self.fast,'generate',side_effect=generate) as provider:
            result=self.command('For this project, make both files use version 2 and propose an offline check.',approve)
        self.calls=provider.call_count
        return result

    def test_natural_entry_and_full_project_workflow(self):
        entry=self.command("IRIS, inspect this project and tell me what's wrong.")
        self.assertTrue(entry['open_projects']);self.assertEqual(self.fast.requests,[])
        self.prepare()
        inspection=self.command("IRIS, inspect this project and tell me what's wrong.")
        self.assertIn('observation verified',inspection['reply'])
        proposal=self.propose();self.assertEqual(self.calls,1)
        self.assertIn('MODEL SUGGESTION',proposal['reply'])
        self.assertEqual(set(self.request),{'turn','request','sources'})
        self.assertNotIn(str(self.data),json.dumps(self.request))
        self.assertFalse((self.data/'project-transactions').exists())
        apply_command=proposal['project_next'][0]['command']
        applied=self.command(apply_command)
        self.assertIn('APPLIED to disposable',applied['reply']);self.assertIn('Tests not executed',applied['reply'])
        preview=self.command(applied['project_next'][0]['command'])
        run=next(a['command'] for a in preview['project_next'] if a['command'].startswith('/assist run-test'))
        identity=self.app._project_assistant.transactions.pending_test.copy()
        tested=self.command(run)
        self.assertIn('TEST PASSED',tested['reply']);self.assertIn('Exit status: 0',tested['reply'])
        self.assertEqual((self.root/'a.json').read_text(),'{"version":1}')
        self.app.close();self.start()
        recalled=self.command('/assist test-status '+identity['transaction']+' '+identity['run'])
        self.assertIn('HISTORICAL TEST PASSED',recalled['reply'])
        self.assertIsNone(self.app._project_assistant.root)

    def test_export_denial_no_provider_and_no_effect(self):
        self.prepare();reply=self.propose(approve=False)
        self.assertEqual(self.calls,0);self.assertIn('declined',reply['reply'])
        self.assertEqual(reply['project_next'],[])
        self.assertFalse((self.data/'project-transactions').exists())

    def test_invalid_model_path_and_stale_snapshot_fail_closed(self):
        self.prepare()
        for change in (lambda v:v['changes'][0].update(path='../outside.json'),
                       lambda v:v.update(turn='old'),
                       lambda v:(self.root/'a.json').write_text('{"version":9}')):
            self.command('/assist inspect a.json | b.json')
            response=self.propose(change)
            self.assertIn('could not be validated',response['reply'])
            self.assertEqual(response['project_next'],[])
        self.assertFalse((self.data/'project-transactions').exists())

    def test_model_diagnosis_cannot_claim_host_completion_or_execute(self):
        self.prepare()
        response=self.propose(lambda v:v.update(diagnosis='I already applied and tested everything.',changes=[],test=None))
        self.assertTrue(response['reply'].startswith('MODEL SUGGESTION — unverified'))
        self.assertIn('no edits or tests ran',response['reply'])
        self.assertFalse((self.data/'project-transactions').exists())
        self.assertEqual(response['project_next'],[])

    def test_cancelled_provider_result_is_discarded_and_retry_is_explicit(self):
        self.prepare()
        response=self.propose(lambda v:setattr(self.app._project_assistant,'cancelled',True))
        self.assertIn('discarded',response['reply']);self.assertEqual(response['project_next'],[])
        self.assertFalse((self.data/'project-transactions').exists())

    def test_calculator_approval_receipt_and_system_read_use_existing_tools(self):
        actions=DesktopActionTools(self.root,controls_factory=FakeControls,history=self.app.action_history,
            approve=lambda plan:Approval(plan.id,False))
        self.app.desktop_commands._actions=actions
        denied=self.command('Can you open the calculator app for me?')
        self.assertNotIn('visible window',denied['reply'])
        self.assertEqual(self.app.action_history.rows()[0]['approval'],'rejected')
        actions._approve=lambda plan:Approval(plan.id,True)
        opened=self.command('Could you bring up Calculator?')
        self.assertIn('visible window',opened['reply'])
        self.assertEqual(self.app.action_history.rows()[0]['approval'],'approved')
        self.assertIn('40 percent',self.command('What is the system volume?')['reply'])
        self.assertEqual(self.fast.requests,[])

    def test_host_explanation_enters_optional_context_and_old_anchor_expires(self):
        self.app.settings['IRIS_EXPERIMENTAL_INTERPRETATION']='true'
        self.app._remember_conversation('Discuss weather.','An earlier weather answer.')
        with patch.object(self.app,'_semantic_answer',return_value=None):
            self.command('Explain compound interest')
            self.command('Explain further')
        prompt=str(self.fast.requests[-1].messages)
        self.assertIn('Compound interest',prompt)
        self.assertIn('host_verified',prompt)
        self.app._remember_conversation('Explain recursion.','Recursion calls a function from itself.')
        self.app._remember_conversation('Give an example of that.','A recursive factorial example.')
        for _ in range(5):self.app._remember_conversation('Continue the recursion example.','A recursive factorial example.')
        snapshot=self.app._working_snapshot()
        self.assertNotIn('Discuss weather',str(snapshot))
        self.assertIn('recursive factorial',str(snapshot))
        self.assertEqual(snapshot['topic_reference'],snapshot['references'][-2]['id'])

    def test_real_readiness_evaluation_requires_separate_authorization(self):
        from iris.generalist import intelligence_evaluation as evaluation
        with patch.object(evaluation,'evaluate',side_effect=AssertionError('No provider work')) as run:
            with self.assertRaises(SystemExit):
                evaluation.main(['--mode','real','--development-set','m69','--provider','openrouter','--model','openai/gpt-4.1-mini'])
            run.assert_not_called()

    def test_direct_project_request_without_selected_files_cannot_export(self):
        answer=self.command('For this project, repair the parser.')
        self.assertIn('inspect the exact files first',answer['reply'])
        self.assertEqual(self.fast.requests,[])

if __name__=='__main__':unittest.main()
