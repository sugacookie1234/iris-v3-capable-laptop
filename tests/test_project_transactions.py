import json
import os
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest.mock import patch

from tests import test_project_assistant as fixtures
from iris.generalist.project_execution import digest
from iris.generalist import project_transactions as tx
from iris.tools.limited_process import LimitedHelper,ProcessJob,run_limited


def fail_mid(parent,payload):
    original=tx.write_new
    def write(root,name,value):
        if name=='nested/b.json':raise OSError('fixture disk failure')
        return original(root,name,value)
    with patch.object(tx,'write_new',side_effect=write):return tx.apply_transaction(parent,payload)


def fail_publish(parent,payload):
    with patch.object(tx.os,'rename',side_effect=OSError('fixture interrupted publish')):
        return tx.apply_transaction(parent,payload)


def fail_after_publish(parent,payload):
    original=tx.journal
    def journal(root,state,files=None):
        if state=='applied':raise OSError('fixture crash after publication')
        return original(root,state,files)
    with patch.object(tx,'journal',side_effect=journal):return tx.apply_transaction(parent,payload)


def slow_stage(parent,payload):
    original=tx.write_new
    def write(root,name,value):
        original(root,name,value)
        if name=='a.json':time.sleep(10)
    with patch.object(tx,'write_new',side_effect=write):return tx.apply_transaction(parent,payload)


@unittest.skipUnless(os.name=='nt','Windows transaction publication and Job Objects')
class TransactionTests(unittest.TestCase):
    setUp=fixtures.ProjectAssistantTests.setUp
    start=fixtures.ProjectAssistantTests.start
    command=fixtures.ProjectAssistantTests.command

    def prepare(self):
        (self.root/'a.json').write_text('{"version":1}',encoding='utf8')
        (self.root/'nested').mkdir(exist_ok=True)
        (self.root/'nested/b.json').write_text('{"version":1}',encoding='utf8')
        self.command('/assist select '+str(self.root))
        answer=self.command('/assist inspect a.json | nested/b.json')['reply']
        self.assertIn('observation verified',answer)
        sources=self.app._project_assistant.report['sources']
        changes=[{'path':s['path'],'base_sha256':s['sha256'],'replacement':'{"version":2}'} for s in sources]
        reply=self.command('/assist transaction '+json.dumps(changes))['reply']
        self.assertIn('PROPOSED multi-file',reply)
        self.changes=changes;self.plan=self.app._project_assistant.transactions.pending
        self.identity=self.plan['id'];self.operation=self.data/'project-transactions'/self.identity
        return '/assist apply-transaction '+self.identity+' '+digest(self.plan)

    def apply(self):
        command=self.prepare();reply=self.command(command)['reply']
        self.assertIn('APPLIED to disposable',reply)
        return command

    def prepare_test(self,expected=2):
        config={'name':'json-contract','expected':{'a.json':{'version':expected},'nested/b.json':{'version':expected}}}
        reply=self.command('/assist test-preview '+self.identity+' '+json.dumps(config))['reply']
        self.assertIn('TEST PREVIEW',reply)
        self.request=self.app._project_assistant.transactions.pending_test
        return '/assist run-test '+self.request['run']+' '+digest(self.request)

    def test_two_file_apply_separate_test_and_restart_recall(self):
        self.apply()
        self.assertEqual(json.loads((self.root/'a.json').read_text()),{'version':1})
        self.assertFalse((self.operation/'stage').exists())
        for path in ('a.json','nested/b.json'):
            self.assertEqual(json.loads((self.operation/'project'/path).read_text()),{'version':2})
        reply=self.command(self.prepare_test())['reply']
        self.assertIn('TEST PASSED',reply)
        self.assertIn('Exit status: 0',reply)
        self.app.close();self.start()
        answer=self.command('/assist test-status '+self.identity+' '+self.request['run'])['reply']
        self.assertIn('HISTORICAL TEST PASSED',answer)
        self.assertIn('No execution or authority',answer)
        self.assertIsNone(self.app._project_assistant.root)
        self.assertEqual(self.fast.requests,[])

    def test_denial_has_no_transaction_files(self):
        command=self.prepare()
        self.assertIn('not verified',self.command(command,False)['reply'])
        self.assertFalse(self.operation.exists())
        self.assertIn('could not be validated',self.command(command)['reply'])

    def test_all_sources_validated_before_any_write(self):
        command=self.prepare();(self.root/'nested/b.json').write_text('{"version":9}')
        self.assertIn('not verified',self.command(command)['reply'])
        self.assertFalse(self.operation.exists())

    def test_same_bytes_new_identity_stale(self):
        command=self.prepare();file=self.root/'a.json';file.rename(self.root/'old.json');file.write_text('{"version":1}')
        self.assertIn('not verified',self.command(command)['reply'])
        self.assertFalse(self.operation.exists())

    def test_bad_paths_and_duplicate_targets(self):
        for path in ('../outside.json','.env','C:\\outside.json','a.json:stream'):
            with self.assertRaises((ValueError,PermissionError)):tx.relative(path)
        self.prepare();self.changes[1]=dict(self.changes[0])
        self.assertIn('could not be validated',self.command('/assist transaction '+json.dumps(self.changes))['reply'])
        self.assertIsNone(self.app._project_assistant.transactions.pending)

    def test_reparse_guard_rejects_target(self):
        from iris.generalist.project_assistant import selected_root
        with patch.object(Path,'is_symlink',return_value=True):
            with self.assertRaises(ValueError):selected_root(self.root)

    def test_mid_stage_failure_preserves_data(self):
        command=self.prepare()
        with patch.object(tx,'apply_transaction',fail_mid):reply=self.command(command)['reply']
        self.assertIn('not verified',reply)
        self.assertFalse((self.operation/'project').exists())
        staged=self.operation/'stage/a.json';self.assertTrue(staged.exists())
        staged.write_text('concurrent user data')
        self.assertIn('could not be validated',self.command('/assist recovery-preview '+self.identity)['reply'])
        self.assertEqual(staged.read_text(),'concurrent user data')
        self.assertIn('PARTIAL',self.command('/assist transaction-status '+self.identity)['reply'])

    def recovery(self,handler):
        command=self.prepare()
        with patch.object(tx,'apply_transaction',handler):self.command(command)
        self.app.close();self.start()
        reply=self.command('/assist recovery-preview '+self.identity)['reply']
        self.assertIn('RECOVERY PREVIEW',reply)
        value=self.app._project_assistant.transactions.pending_recovery
        reply=self.command('/assist recover-transaction '+self.identity+' '+digest(value))['reply']
        self.assertIn('RECOVERED',reply)
        self.assertIn('APPLIED with matching host receipt',self.command('/assist transaction-status '+self.identity)['reply'])
        self.assertFalse((self.operation/'stage').exists())

    def test_restart_recovery_before_publish(self):self.recovery(fail_publish)
    def test_restart_recovery_after_publish(self):self.recovery(fail_after_publish)

    def test_recovery_never_overwrites_concurrent_changes(self):
        command=self.prepare()
        with patch.object(tx,'apply_transaction',fail_publish):self.command(command)
        self.command('/assist recovery-preview '+self.identity)
        value=self.app._project_assistant.transactions.pending_recovery
        file=self.operation/'stage/a.json';file.write_text('{"owner":"new work"}')
        reply=self.command('/assist recover-transaction '+self.identity+' '+digest(value))['reply']
        self.assertIn('not verified',reply);self.assertEqual(json.loads(file.read_text()),{'owner':'new work'})

    def test_cancel_staging_keeps_partial_unpublished(self):
        command=self.prepare();answers=[]
        with patch.object(tx,'apply_transaction',slow_stage),patch.object(self.app,'approve',return_value=True):
            thread=threading.Thread(target=lambda:answers.append(self.app.chat(command)['reply']));thread.start()
            deadline=time.monotonic()+7
            while not (self.operation/'stage/a.json').exists() and time.monotonic()<deadline:time.sleep(.03)
            self.assertTrue((self.operation/'stage/a.json').exists())
            self.app.chat('/assist cancel');thread.join(5)
            self.assertFalse(thread.is_alive())
        self.assertIn('not verified',answers[0]);self.assertFalse((self.operation/'project').exists())

    def test_test_denial_and_no_duplicate_run(self):
        self.apply();command=self.prepare_test()
        self.assertIn('not verified',self.command(command,False)['reply'])
        self.assertFalse((self.operation/'runs').exists())
        self.assertIn('could not be validated',self.command(command)['reply'])

    def test_failed_test_does_not_verify_task(self):
        self.apply();reply=self.command(self.prepare_test(9))['reply']
        self.assertIn('TEST FAILED',reply);self.assertIn('Exit status: 1',reply)

    def test_stale_test_approval(self):
        self.apply();command=self.prepare_test()
        (self.operation/'project/a.json').write_text('{"version":3}')
        self.assertIn('not verified',self.command(command)['reply'])
        self.assertFalse((self.operation/'runs').exists())

    def test_modified_result_cannot_forge_passing_receipt(self):
        self.apply();self.command(self.prepare_test(9))
        artifact=self.operation/'runs'/self.request['run']/'result.json'
        value=json.loads(artifact.read_text());value['state']='passed';value['process']['exit_code']=0
        artifact.write_text(json.dumps(value))
        self.assertIn('STALE OR UNVERIFIED',self.command('/assist test-status '+self.identity+' '+self.request['run'])['reply'])

    def test_journal_without_host_approval_cannot_recover(self):
        self.apply()
        with patch.object(self.app.action_history,'rows',return_value=[]):
            self.assertIn('could not be validated',self.command('/assist recovery-preview '+self.identity)['reply'])

    def test_multi_project_isolation(self):
        self.apply();other=self.root.parent/'other';other.mkdir()
        self.command('/assist select '+str(other))
        config={'name':'json-contract','expected':{'a.json':{},'nested/b.json':{}}}
        self.assertIn('could not be validated',self.command('/assist test-preview '+self.identity+' '+json.dumps(config))['reply'])

    def test_unknown_runner_and_malformed_preview(self):
        self.apply()
        self.assertIn('could not be validated',self.command('/assist test-preview '+self.identity+' {"name":"shell","command":"anything"}')['reply'])
        command=self.prepare_test();self.command('/assist test-preview '+self.identity+' {bad')
        self.assertIn('could not be validated',self.command(command)['reply'])

    def test_progress_route_does_not_restore_authority(self):
        self.apply();identity=self.identity;self.app.close();self.start()
        self.assertIn('APPLIED',self.app.project_transaction_status(identity))
        self.assertIsNone(self.app._project_assistant)
        self.assertIn('unverified',self.app.project_transaction_status('../outside'))


    def test_stored_pass_does_not_verify_new_revision(self):
        self.apply();self.command(self.prepare_test())
        (self.operation/'project/a.json').write_text('{"version":99}')
        self.assertIn('STALE OR UNVERIFIED',self.command('/assist test-status '+self.identity+' '+self.request['run'])['reply'])

    def test_extra_files_preserved_and_not_published_as_approved(self):
        command=self.prepare()
        with patch.object(tx,'apply_transaction',fail_publish):self.command(command)
        extra=self.operation/'stage/owner.txt';extra.write_text('concurrent work')
        self.assertIn('could not be validated',self.command('/assist recovery-preview '+self.identity)['reply'])
        self.assertEqual(extra.read_text(),'concurrent work')

    def test_duplicate_apply_never_repeats_effects(self):
        command=self.apply()
        before=list((self.operation/'events').iterdir())
        self.assertIn('could not be validated',self.command(command)['reply'])
        self.assertEqual(before,list((self.operation/'events').iterdir()))

    def test_modified_stdout_artifact_rejected(self):
        self.apply();self.command(self.prepare_test())
        (self.operation/'runs'/self.request['run']/'stdout.txt').write_text('forged output')
        self.assertIn('STALE OR UNVERIFIED',self.command('/assist test-status '+self.identity+' '+self.request['run'])['reply'])

    def test_audit_failure_prevents_transaction(self):
        command=self.prepare()
        with patch.object(self.app.action_history,'begin',side_effect=OSError):reply=self.command(command)['reply']
        self.assertIn('not verified',reply);self.assertFalse(self.operation.exists())


@unittest.skipUnless(os.name=='nt','Windows Job Objects')
class LimitedProcessTests(unittest.TestCase):
    def run_fixture(self,code,**kwargs):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}
            return run_limited([getattr(sys,'_base_executable',sys.executable),'-I','-S','-B','-c','import sys; sys.stdin.buffer.read(); '+code],folder,env,b'fixture',**kwargs)

    def test_exit_and_stderr(self):
        value=self.run_fixture('print("fixture error",file=sys.stderr);sys.exit(7)')
        self.assertEqual(value['exit_code'],7,repr(value));self.assertIn('fixture error',value['stderr'])
        self.assertTrue(value['job_limits']['kill_on_close'])

    def test_timeout(self):
        self.assertEqual(self.run_fixture('import time;time.sleep(5)',timeout=.15)['state'],'timeout')

    def test_cancellation(self):
        self.assertEqual(self.run_fixture('import time;time.sleep(5)',cancelled=lambda:True)['state'],'cancelled')

    def test_output_cap(self):
        result=self.run_fixture('print("x"*50000)',output_limit=128)
        self.assertEqual(result['state'],'output_limit',repr(result));self.assertEqual(len(result['stdout']),128)

    def test_child_process_limit(self):
        code='import subprocess\ntry:\n p=subprocess.Popen([sys.executable,"-c","import time;time.sleep(10)"]);p.wait(timeout=2);print(p.returncode)\nexcept OSError:\n print("blocked")'
        result=self.run_fixture(code)
        self.assertEqual(result['state'],'exited')
        self.assertNotEqual(result['stdout'].strip(),'0')

    def helper(self,code,**kwargs):
        env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}
        helper=LimitedHelper([getattr(sys,'_base_executable',sys.executable),'-I','-S','-B','-u','-c',
            'import sys,time\nfor line in sys.stdin:\n line=line.strip()\n '+code],None,env,**kwargs)
        self.addCleanup(helper.close);return helper

    def test_helper_answers_in_turn_with_fresh_limits_for_each_request(self):
        helper=self.helper('print(line.upper())')
        with patch.object(ProcessJob,'limit',autospec=True,side_effect=ProcessJob.limit) as limited:
            for word in ('one','two','x'*30000):self.assertEqual(helper.ask(word.encode())['stdout'].strip(),word.upper())
        self.assertEqual(limited.call_count,3)
        helper.close();self.assertIsNotNone(helper.process.poll());self.assertFalse(helper.reader.is_alive())
        self.assertEqual(helper.ask(b'again')['state'],'exited')

    def test_helper_ends_on_timeout_overflow_or_exit(self):
        for code,state,limits in (('time.sleep(5)','timeout',{'timeout':.15}),('print("x"*50000)','output_limit',{}),('sys.exit(3)','exited',{})):
            with self.subTest(state=state):
                helper=self.helper(code,output_limit=128)
                self.assertEqual(helper.ask(b'go',**limits),{'state':state,'stdout':''})
                self.assertIsNotNone(helper.process.poll());self.assertFalse(helper.reader.is_alive())

    def test_helper_refuses_loose_bounds(self):
        helper=self.helper('print(line)')
        for payload,limits in ((b'a',{'timeout':6}),(b'a\nb',{}),(b'a'*160001,{})):
            with self.subTest(size=len(payload)),self.assertRaises(ValueError):helper.ask(payload,**limits)


