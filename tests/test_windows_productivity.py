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


class BusyCalculator(ObservedFixture):
    def open_calculator(self):raise UnsupportedTarget('No single new Calculator window appeared.')


# Module level, because tools run in their own process and these must reach it.
def fixture_worker(plan_json,approved_digest):
    return p.execute_plan(p.ProductivityPlan(**json.loads(plan_json)),approved_digest,ObservedFixture())
def busy_worker(plan_json,approved_digest):
    return p.execute_plan(p.ProductivityPlan(**json.loads(plan_json)),approved_digest,BusyCalculator())
def lost_worker(plan_json,approved_digest):raise OSError('worker lost')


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
    def asked(self,text,approve=False):
        """The reply to a plain request, and every approval prompt the owner would have seen."""
        prompts=[]
        with patch.object(self.app,'approve',side_effect=lambda summary,*a,**k:(prompts.append(summary),approve)[1]):
            return self.app.chat(text),prompts
    def test_commands_preview_and_review_buttons_without_provider(self):
        result=self.chat('/windows calculate 125 times 48')
        self.assertIn('6000',json.dumps(p.arithmetic('125*48')))
        self.assertEqual(result['route'],'LOCAL');self.assertEqual(len(result['windows_next']),1)
        self.assertIn('confirm',result['windows_next'][0]['command'])
        self.assertEqual(self.fast.requests,[]);self.assertEqual(self.app.action_history.rows(),[])
    def test_plain_request_asks_once_with_the_exact_action(self):
        result,prompts=self.asked('Use the calculator to work out 125 times 48')
        self.assertEqual(len(prompts),1);self.assertIn('125 \u00d7 48',prompts[0]);self.assertIn('left alone',prompts[0])
        self.assertIn('Nothing was opened or changed',result['reply']);self.assertFalse(result['windows_productivity'])
        self.assertIn('What would',self.asked('Open Notepad and write this down.')[0]['reply'])
        result,prompts=self.asked('Hello from a note.')
        self.assertIn('Hello from a note.',prompts[0]);self.assertRegex(prompts[0],r'File: .*iris-productivity-[a-f0-9]{32}.*-note\.txt')
        self.assertIn('Nothing was opened or changed',result['reply'])
        for text in ('Open my project folder.','Find the README in this project.','Show me the note folder'):
            result,prompts=self.asked(text);self.assertIn('folder open yet',result['reply']);self.assertEqual(prompts,[])
        self.assertEqual(self.fast.requests,[])
    def test_plain_requests_are_recognised_and_others_left_alone(self):
        for text,expected in (('Calculate 1,250 + 3','1,250 + 3'),("what's 9 x 9 on the calculator?",'9 x 9'),
                ('Hey IRIS, could you open calculator and work out 12 times 7 please','12 times 7'),
                ('Use the calculator to work out twelve times seven','12 times 7'),
                ("what's twenty-one plus two hundred and five on the calculator?",'21 plus 205'),
                ('calculate a thousand and five minus nine hundred','1005 minus 900'),('calculate 40 divided by eight','40 divided by 8'),
                ('calculate twelve seven times two',None),('calculate twenty ten plus one',None),('calculate five divided by zero',None),
                ('calculate one hundred and times two',None),('calculate one million plus one',None),
                ('open calculator',None),('calculate my average grade',None),('What is 12 times 7?',None),
                ("don't open calculator and do 1 + 1",None),('Calculate 5 / 0',None)):
            self.assertEqual(p.asked_sum(text),expected,text)
        session=p.ProductivitySession(self.app)
        for text,note in (('Write "buy mugs" in Notepad.','buy mugs'),('open notepad and type: call the dentist','call the dentist')):
            self.assertEqual(json.loads(session.request(text)[0].removeprefix('/windows note ')),note)
        for text in ('open notepad','write it in notepad','open my downloads folder','change the music to jazz','write an essay about notepads'):
            self.assertEqual(session.request(text),(None,None),text)
    def test_every_number_word_phrase_is_read_back_exactly(self):
        small=list(p._UNITS);tens=list(p._TENS)
        def say(n):
            if n<20:return small[n]
            if n<100:return tens[n//10-2]+('-'+small[n%10] if n%10 else '')
            if n<1000:return small[n//100]+' hundred'+(' and '+say(n%100) if n%100 else '')
            return say(n//1000)+' thousand'+(' '+say(n%1000) if n%1000 else '')
        for n in [*range(0,2200),9999,12345,100000,999999]:self.assertEqual(p.number_words(say(n)),str(n),say(n))
        for bad in ('','and','hundred','zero hundred','twelve hundred thousand','thousand','one hundred zero','five thousand and','a','twenty zero'):
            self.assertIsNone(p.number_words(bad),bad)
    def test_follow_up_changes_the_same_note(self):
        def cleanup():
            token=self.app._windows_productivity.workspace
            if token:shutil.rmtree(p.workspace_path(token))
        self.addCleanup(cleanup)
        with patch.object(p,'execute_windows',fixture_worker):
            for text,body in (('Open Notepad and write: Order 200 mugs','Order 200 mugs'),
                              ('In that note, change 200 to 250','Order 250 mugs'),
                              ('Add pay the deposit to the note','Order 250 mugs\npay the deposit')):
                result,prompts=self.asked(text,True)
                self.assertIn('Your note is saved',result['reply'],text);self.assertEqual(len(prompts),1)
                session=self.app._windows_productivity
                self.assertEqual(p.snapshot(p.workspace_path(session.workspace)/session.note)['text'],body)
            self.assertIn('Replace: 250\nWith: 300',self.asked('In that note, change 250 to 300')[1][0])
            path=p.workspace_path(session.workspace)/session.note
            def changed(*a,**k):path.write_text('Somebody else was here');return True
            with patch.object(self.app,'approve',side_effect=changed):reply=self.app.chat('In that note, change 250 to 300')['reply']
            self.assertIn('stopped before changing anything',reply);self.assertIn('file changed',reply)
            self.assertEqual(path.read_text(),'Somebody else was here')
            result,prompts=self.asked('Change purple to green in the note');self.assertIn("can't do that one",result['reply']);self.assertEqual(prompts,[])
    def test_an_unfinished_action_says_what_stopped_it(self):
        with patch.object(p,'execute_windows',lost_worker):
            reply=self.asked('Calculate 2 + 2',True)[0]['reply']
        self.assertIn('lost track',reply);self.assertNotIn('Nothing was',reply)
        with patch.object(p,'execute_windows',busy_worker):
            reply=self.asked('Calculate 2 + 2',True)[0]['reply']
        self.assertIn("didn't finish",reply);self.assertIn('no single new Calculator window appeared',reply);self.assertNotIn('is 4',reply)
    def test_denial_stale_preview_shutdown_and_cancellation(self):
        first=self.chat('/windows calculate 125 times 48')['windows_next'][0]['command']
        second=self.chat('/windows calculate 2 plus 3')['windows_next'][0]['command']
        self.assertIn('could not',self.chat(first)['reply'])
        # An invalid/stale attempt discards the pending plan rather than retaining authority.
        second=self.chat('/windows calculate 2 plus 3')['windows_next'][0]['command']
        with patch.object(p,'execute_windows',side_effect=AssertionError('no live launch')):
            result=self.chat(second)
        self.assertIn('Not verified',result['reply']);self.assertIn('could not',self.chat(second)['reply'])
        self.app.turn_lock.acquire()
        try:self.assertIn('Cancellation',self.chat('Cancel the current operation.')['reply'])
        finally:self.app.turn_lock.release()
        self.chat('/windows calculate 1+2');self.app.close();self.assertIsNone(self.app._windows_productivity.pending)
    def test_council_does_not_receive_workflow_content(self):
        result=self.chat('Calculate 125 times 48.',mode='council')
        self.assertIn('automatic mode',result['reply']);self.assertEqual(self.fast.requests,[])
    def test_audit_failure_and_late_approval_block_effects(self):
        command=self.chat('/windows calculate 125 times 48')['windows_next'][0]['command']
        with patch.object(self.app.action_history,'begin',side_effect=OSError):
            self.assertIn('Not verified',self.chat(command,True)['reply'])
        command=self.chat('/windows calculate 125 times 48')['windows_next'][0]['command']
        def cancel(*a,**k):self.app._windows_productivity.cancel();return True
        with patch.object(self.app,'approve',side_effect=cancel):self.assertIn('Not verified',self.app.chat(command)['reply'])
    def test_simulated_worker_receipt_is_never_live_success(self):
        command=self.chat('/windows calculate 125 times 48')['windows_next'][0]['command']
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
        result=self.chat('Find the README in this project.',True)
        self.assertIn('I found 1 file, sir',result['reply'])
        history=self.app.action_history.rows()
        self.assertEqual(history[0]['verification'],'verified')
        self.assertIn('result_sha256',history[0]['components'])
        restarted=p.ProductivitySession(self.app)
        self.assertIsNone(restarted.workspace)
        self.assertIn('Historical receipt',restarted.status()['reply'])


class AdapterTests(unittest.TestCase):
    def setUp(self):
        quick=patch.object(WindowsAutomation,'waiting',0);quick.start();self.addCleanup(quick.stop)  # only the least number of looks
    def test_quick_looks_still_wait_for_a_slow_window(self):
        backend=WindowsAutomation();clock=[0.0]
        def call(op,**data):
            clock[0]+=.1  # far quicker than the 2 to 3 s a look used to take
            return {'windows':[{'identity':{'hwnd':1},'path':str(Path('C:/approved'))}] if clock[0]>4 else []}
        with patch.object(WindowsAutomation,'waiting',8),patch.object(backend,'call',call),patch.object(backend,'launch'), \
                patch('time.monotonic',lambda:clock[0]),patch('time.sleep',lambda s:clock.__setitem__(0,clock[0]+s)):
            self.assertEqual(backend.explorer(Path('C:/approved'))['identity'],{'hwnd':1})
            with self.assertRaises(UnsupportedTarget):backend.explorer(Path('C:/never'))
        self.assertLess(clock[0],14)  # and the wait does end
    def test_existing_calculator_is_never_cleared(self):
        # An owner's Calculator, visible or in the background, can never become the target (M7.2: a new one may).
        backend=WindowsAutomation();owner={'identity':{'pid':42,'hwnd':7}}
        for before,after in (([owner],[owner]),                                # Windows showed the old one again
                             ([],[owner]),                                     # it was running without a window
                             ([owner],[{'identity':{'pid':42,'hwnd':8}}]),     # a second window of the old process
                             ([owner],[{'identity':{'pid':43,'hwnd':7}}])):    # the old window under another process
            with self.subTest(after=after),patch.object(backend,'launch'),patch('time.sleep'), \
                    patch.object(backend,'call',side_effect=[{'windows':before,'running':[42]}]+[{'windows':after,'running':[42]}]*6):
                with self.assertRaisesRegex(UnsupportedTarget,'already open was not used'):backend.open_calculator()
    def test_only_one_new_calculator_is_accepted(self):
        backend=WindowsAutomation();owner={'identity':{'pid':42,'hwnd':7}};new={'identity':{'pid':50,'hwnd':9}}
        with patch.object(backend,'launch'),patch('time.sleep'), \
                patch.object(backend,'call',side_effect=[{'windows':[owner],'running':[42]},{'windows':[owner]},{'windows':[owner,new]}]):
            self.assertEqual(backend.open_calculator(),new['identity'])
        other={'identity':{'pid':51,'hwnd':10}}
        with patch.object(backend,'launch'),patch('time.sleep'), \
                patch.object(backend,'call',side_effect=[{'windows':[],'running':[]},{'windows':[new,other]}]):
            with self.assertRaises(UnsupportedTarget):backend.open_calculator()
    def test_notepad_reuses_its_own_window_and_refuses_two(self):
        backend=WindowsAutomation();path=Path('C:/x/abc-note.txt')
        row={'name':'abc-note - Notepad','identity':{'pid':1}};stranger={'name':'shopping - Notepad','identity':{'pid':2}}
        def call(rows):return lambda op,**data:{'windows':rows} if op=='discover' else {'text':''}
        with patch.object(backend,'call',side_effect=call([row,stranger])),patch.object(backend,'launch') as launch:
            self.assertEqual(backend.open_notepad(path),{'pid':1});launch.assert_not_called()
        with patch.object(backend,'call',side_effect=call([row,row])),patch.object(backend,'launch') as launch:
            with self.assertRaises(UnsupportedTarget):backend.open_notepad(path)
            launch.assert_not_called()
    def test_a_refusal_names_the_check_that_stopped_it(self):
        backend=WindowsAutomation()
        with patch('iris.integrations.ui_automation.run_limited',return_value={'state':'exited','exit_code':0,'stdout':'{"error":"Stale window."}'}):
            with self.assertRaisesRegex(UnsupportedTarget,'Stale window'):backend.call('discover',app='notepad')
    def test_one_helper_serves_an_action_and_only_a_look_is_asked_again(self):
        made=[]
        class Helper:
            """Answers as scripted; None is a request that got no answer in time."""
            def __init__(self,*a,**k):self.sent=[];self.closed=False;made.append(self)
            def ask(self,payload,timeout):
                request=json.loads(payload);self.sent.append(request['operation']);answer=answers.pop(0)
                if answer is None:return {'state':'timeout','stdout':''}
                return {'state':'answered','stdout':json.dumps({'id':request['id'],**answer})}
            def close(self):self.closed=True
        backend=WindowsAutomation()
        with patch('iris.integrations.ui_automation.LimitedHelper',Helper):
            answers=[{'windows':[]},{'error':'Stale window.'},{'text':'a'},None,{'text':'b'},{'id':1,'text':'late'},{'text':'c'},None,None]
            with backend.action():
                self.assertEqual(backend.call('discover',app='notepad'),{'windows':[]})
                with self.assertRaisesRegex(UnsupportedTarget,'Stale window'):backend.call('document')  # a refusal is an answer
                self.assertEqual(backend.call('document'),{'text':'a'});self.assertEqual(len(made),1)
                with self.assertRaisesRegex(UnsupportedTarget,'timed out'):backend.call('save')
                self.assertEqual((made[0].sent.count('save'),made[0].closed),(1,True))
                self.assertEqual(backend.call('document'),{'text':'b'});self.assertEqual(made[1].sent,['document'])
                self.assertEqual(backend.call('document'),{'text':'c'})  # the answer to another request is not taken
                self.assertTrue(made[1].closed)
                with self.assertRaises(UnsupportedTarget):backend.call('explorer')  # asked twice, and no more
                self.assertEqual(answers,[])
                for action in ('select','save','calculate','navigate'):
                    answers[:]=[None]
                    with self.assertRaises(UnsupportedTarget):backend.call(action)
                    self.assertEqual(answers,[])
            answers=[{'windows':[]}]
            with self.assertRaises(ValueError),backend.action():backend.call('discover',app='notepad');raise ValueError
            self.assertTrue(all(h.closed for h in made))
            self.assertEqual([h.sent for h in made[-5:]],[['select'],['save'],['calculate'],['navigate'],['discover']])
    @unittest.skipUnless(os.name=='nt','Windows PowerShell')
    def test_the_real_helper_answers_several_requests_in_turn(self):
        # Opens nothing: these requests are refused before any window is looked for.
        with WindowsAutomation().action() as backend:
            for _ in range(2):
                with self.assertRaisesRegex(UnsupportedTarget,'Unregistered accessibility operation'):backend.call('run')
                with self.assertRaisesRegex(UnsupportedTarget,'App not allowed'):backend.call('discover',app='chrome')
            self.assertEqual(backend.asked,4);process=backend.helper.process
        self.assertIsNotNone(process.poll())
    def test_a_screen_that_is_off_is_woken_and_a_locked_laptop_refused(self):
        from iris.integrations import screen
        backend=WindowsAutomation()
        def launch(states,locks):
            states,locks=iter(states),iter(locks)
            with patch.object(screen.os,'name','nt'),patch.object(screen,'display',lambda:next(states)),patch.object(screen,'locked',lambda:next(locks)), \
                    patch.object(screen,'_nudge') as nudge,patch.object(screen.ctypes,'WinDLL',create=True),patch.object(screen.time,'sleep'), \
                    patch('iris.integrations.ui_automation.subprocess.Popen') as started,patch('iris.integrations.ui_automation._windows_directory',return_value=Path('C:/Windows')):
                try:backend.launch('calculator');said=''
                except UnsupportedTarget as error:said=str(error)
            return said,nudge.call_count,started.call_count
        self.assertEqual(launch([1],[False]),('',0,1))                 # on: left alone
        self.assertEqual(launch([0,0,1],[False,False]),('',1,1))        # off: woken first, then started
        self.assertEqual(launch([None],[False]),('',0,1))              # unknown: as before
        said,nudges,started=launch([0]*11,[False]);self.assertIn('would not wake',said);self.assertEqual(started,0)
        for locks in ([True],[False,True]):                             # locked before, or found locked on waking
            said,nudges,started=launch([0,1],locks);self.assertIn('locked',said);self.assertEqual(started,0)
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
