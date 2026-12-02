"""Synthetic handlers execute only in disposable workspaces, never owner data."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from functools import partial
from pathlib import Path
import sqlite3
import tempfile
import unittest

from iris.desktop.action_history import ActionHistory
from iris.tools import (ToolRegistry, ToolExecutor, ToolSpec, ToolArgument, ArgumentType,
    AuthorityLevel, AuthorityContext, Approval, ToolCall, RequestOrigin, ResultStatus)
from iris.tools.evidence import EvidenceClaim, argument_digest, assess, result_summary


def write_fixture(root, path, text):
    target=Path(root)/path
    if target.parent != Path(root) or path=='fail.md':
        raise ValueError('Synthetic failure')
    target.write_text(text,encoding='utf-8')
    return {'path':path,'verified':True}


def verify_fixture(root, args, value):
    return (Path(root)/args['path']).read_text(encoding='utf-8') == args['text']


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.history=ActionHistory(self.root/'history.sqlite3')
        registry=ToolRegistry()
        self.spec=ToolSpec('fixture_write','Synthetic file write',AuthorityLevel.YELLOW,True,
            ('write fixture',),('fixture.write',),10,
            (ToolArgument('path','Fixture name',ArgumentType.STRING),ToolArgument('text','Fixture text',ArgumentType.STRING)),True)
        registry.register(self.spec,partial(write_fixture,self.root),verify=partial(verify_fixture,self.root))
        self.executor=ToolExecutor(registry);self.executor.observer=self.history
        self.history.register(self.executor.specifications())

    def run_write(self,path='notes.md',text='synthetic',correlation='turn-1',approve=True,**extra):
        return self.executor.execute(ToolCall('fixture_write',{'path':path,'text':text},RequestOrigin.MODEL),
            authority=AuthorityContext(permissions=frozenset({'fixture.write'})),
            approve=lambda plan:Approval(plan.id,approve),correlation_id=correlation,**extra)

    def claim(self,result):
        return EvidenceClaim(result.receipt_id,result.plan.id,result.plan.spec.name,
            argument_digest(result.plan.spec.name,result.plan.arguments),result.correlation_id)

    def test_verified_write_requires_exact_target_arguments_and_current_request(self):
        result=self.run_write();claim=self.claim(result)
        self.assertTrue(assess(claim,self.history.rows())['supported'])
        for wrong in (replace(claim,argument_digest=argument_digest('fixture_write',{'path':'report.md','text':'synthetic'})),
                      replace(claim,argument_digest=argument_digest('fixture_write',{'path':'notes.md','text':'changed'})),
                      replace(claim,correlation_id='turn-2'),replace(claim,execution_id='unrelated'),
                      replace(claim,capability='workspace_read')):
            self.assertFalse(assess(wrong,self.history.rows())['supported'])
        self.assertIn('verified for this exact operation',result_summary(result,self.history)[0])

    def test_failed_denied_preview_and_unverified_are_not_completion(self):
        for result in (self.run_write('fail.md'),self.run_write(approve=False),self.run_write(dry_run=True)):
            self.assertFalse(result_summary(result,self.history)[1]['supported'])
        self.assertFalse((self.root/'notes.md').exists())
        self.executor._registry._verifiers.clear()
        result=self.run_write()
        self.assertFalse(assess(self.claim(result),self.history.rows())['supported'])
        self.assertEqual(result.status,ResultStatus.SUCCESS)  # Returned is not verified.

    def test_stale_future_pending_and_old_current_results_fail_closed(self):
        result=self.run_write();claim=self.claim(result);rows=self.history.rows()
        self.assertFalse(assess(claim,rows,now=datetime.now(timezone.utc)+timedelta(hours=1))['supported'])
        self.assertFalse(assess(claim,rows,now=datetime.now(timezone.utc)-timedelta(hours=1))['supported'])
        self.assertEqual(assess(claim,rows,historical=True)['state'],'historically_verified')
        self.assertFalse(result_summary(result,self.history,prior_receipts={result.receipt_id})[1]['supported'])
        failed=self.run_write('fail.md',correlation='turn-2')
        self.assertFalse(assess(replace(self.claim(failed),receipt_id=result.receipt_id),self.history.rows())['supported'])
        self.assertFalse(assess(claim,[dict(rows[0],finished=None,outcome='pending')])['supported'])

    def test_fabricated_receipt_and_owner_report_never_enter_host_lookup(self):
        result=self.run_write()
        self.assertFalse(assess({'verified':True,'receipt':vars(self.claim(result))},self.history.rows())['supported'])
        self.assertFalse(assess(replace(self.claim(result),receipt_id='invented'),self.history.rows())['supported'])
        self.assertNotIn('synthetic',self.history.path.read_bytes().decode('latin1'))
        self.assertNotIn('notes.md',str(self.history.rows()))

    def test_changed_approval_arguments_do_not_execute(self):
        preview=self.run_write(dry_run=True)
        changed=self.run_write('report.md',expected=preview.plan)
        self.assertEqual(str(changed.failure.code),'invalid_arguments')
        self.assertFalse((self.root/'report.md').exists())

    def test_rejected_registration_cannot_leave_a_verifier_behind(self):
        registry=ToolRegistry()
        with self.assertRaises(ValueError):registry.register(self.spec,None,verify=lambda args,value:True)
        self.assertNotIn(self.spec.name,registry._verifiers)
        registry.register(self.spec,partial(write_fixture,self.root))
        self.assertNotIn(self.spec.name,registry._verifiers)

    def test_audit_binding_failure_blocks_required_execution(self):
        from unittest.mock import patch
        with patch.object(self.history,'bind',side_effect=OSError('synthetic failure')):
            result=self.run_write(require_audit=True)
        self.assertEqual(result.status,ResultStatus.FAILED)
        self.assertFalse((self.root/'notes.md').exists())
        self.assertFalse(assess(self.claim(result),self.history.rows())['supported'])

    def test_additive_migration_keeps_legacy_evidence_unbound(self):
        path=self.root/'old.sqlite3'
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE action_receipts (sequence INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,tool TEXT NOT NULL,origin TEXT NOT NULL,started TEXT NOT NULL,finished TEXT,approval TEXT NOT NULL,outcome TEXT NOT NULL,verification TEXT NOT NULL,failure TEXT,components TEXT NOT NULL)')
            now=datetime.now(timezone.utc).isoformat()
            db.execute('INSERT INTO action_receipts(id,tool,origin,started,finished,approval,outcome,verification,components) VALUES (?,?,?,?,?,?,?,?,?)',('legacy','fixture_write','model',now,now,'approved','returned','verified','{}'))
        db.close()
        legacy=ActionHistory(path).rows()[0]
        self.assertEqual(legacy['id'],'legacy');self.assertIsNone(legacy['argument_digest'])
        self.assertFalse(assess(EvidenceClaim('legacy','x','fixture_write','x','x'),[legacy])['supported'])


class WorkflowIntegrationTests(unittest.TestCase):
    def test_interrupted_active_step_is_unknown_and_never_replayed(self):
        from unittest.mock import patch
        from tests import test_controlled_plan as fixtures
        h=fixtures.PlanRuntimeTests();h.setUp();self.addCleanup(h.doCleanups)
        h.preview()
        with patch.object(h.app.brain._tool_executor,'_execute',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):h.confirm()
        run=h.app._plan_run
        self.assertEqual(run.state,'uncertain')
        outcome=run.outcome()
        self.assertEqual(outcome['steps'][0]['status'],'uncertain')
        self.assertEqual(outcome['steps'][0]['claim_support']['state'],'unknown')
        count=len(h.app.action_history.rows())
        status=h.app.chat('/plan-status '+run.plan.id)
        self.assertIn('1 later steps were not executed',status['reply'])
        self.assertIn('outcome unknown',status['reply'])
        self.assertEqual(len(h.app.action_history.rows()),count)

    def test_twelve_six_turn_workflows_have_exact_expected_evidence(self):
        from tests import m64_scenarios
        report=m64_scenarios.evaluate()
        for case in report['reports']:
            with self.subTest(case=case['case']):
                self.assertTrue(all(case['expected_checks'].values()),case['expected_checks'])
        self.assertEqual(report['cases'],12);self.assertEqual(report['turns'],72)

    def test_historical_wrong_target_or_execution_cannot_support_project_summary(self):
        from tests import test_project_continuity as fixtures
        h=fixtures.ProjectLifecycleTests();h.setUp();self.addCleanup(h.doCleanups)
        h.fixture.preview();h.fixture.confirm()
        self.assertEqual(h.app._projects.summary(h.project['id'],h.app.action_history).count('previously verified'),2)
        with h.app.action_history._db() as db:
            db.execute("UPDATE action_receipts SET argument_digest='wrong-target'")
        summary=h.app._projects.summary(h.project['id'],h.app.action_history)
        self.assertNotIn('previously verified',summary)
        self.assertIn('outcome unknown',summary)

    def test_passive_claims_and_negative_contexts(self):
        from iris.generalist.interpretation import verification_followup
        positives=['The document has been updated.','I wrote the changes successfully.',
            'The changes are now on disk.','All tests passed.','The bug has been fixed and verified.',
            'The build succeeded.','I opened the application.','The task is complete.',
            'I scheduled the workflow.','The operation finished successfully.',
            'The message was delivered.','I published the update.']
        for response in positives:
            with self.subTest(response=response):self.assertIsNotNone(verification_followup('What next?',response))
        for response in ('How do I save a file?','The documentation says the file was saved.',
                         'Do not say the tests passed.','If the tests passed, what should I do next?',
                         '"All tests passed."','Hypothetically, all tests passed.',
                         'Previously, the task was complete. Current status is unknown.'):
            with self.subTest(response=response):self.assertIsNone(verification_followup('What next?',response))

    def test_audit_outage_and_prior_receipt_do_not_duplicate_or_verify_effects(self):
        from unittest.mock import patch
        h=EvidenceTests();h.setUp();self.addCleanup(h.doCleanups)
        result=h.run_write()
        before=len(h.history.rows())
        with patch.object(h.history,'rows',side_effect=OSError('synthetic unavailable')):
            text,check=result_summary(result,h.history)
        self.assertFalse(check['supported']);self.assertIn('unverified',text)
        self.assertEqual(len(h.history.rows()),before)
        self.assertFalse(result_summary(result,h.history,prior_receipts=None)[1]['supported'])


if __name__=='__main__':unittest.main()
