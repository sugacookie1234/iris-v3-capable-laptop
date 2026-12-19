"""Host-owned productivity workflows, explicit previews and single-use approvals."""
from dataclasses import dataclass, asdict
from decimal import Decimal, localcontext, InvalidOperation
from functools import partial
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time
from uuid import uuid4

from iris.integrations.ufo_notepad import validated_text
from iris.integrations.ui_automation import WindowsAutomation, SimulatedAutomation
from iris.tools import (ToolRegistry,ToolExecutor,ToolSpec,ToolArgument,ArgumentType,
    AuthorityContext,AuthorityLevel,ToolCall,RequestOrigin,ResultStatus)
from iris.tools.evidence import result_summary
from iris.tools.windows_paths import locked_path
from iris.tools.workspace import list_files,read_text


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True).encode()).hexdigest()


def arithmetic(expression):
    if type(expression) is not str:raise ValueError('Enter a bounded arithmetic expression.')
    value=expression.lower().strip().rstrip('.!?')
    for word,op in (('multiplied by','*'),('times','*'),('plus','+'),('minus','-'),('divided by','/')):
        value=value.replace(word,op)
    match=re.fullmatch(r'\s*(\d{1,6})\s*([+*/-])\s*(\d{1,6})\s*',value)
    if not match:raise ValueError('Use two nonnegative integers up to 999999 and +, -, times or divided by.')
    left,operator,right=match.groups()
    left=str(int(left));right=str(int(right))
    a,b=Decimal(left),Decimal(right)
    if operator=='/' and b==0:raise ValueError('Division by zero is not allowed.')
    with localcontext() as ctx:
        ctx.prec=32
        answer={'+':lambda:a+b,'-':lambda:a-b,'*':lambda:a*b,'/':lambda:a/b}[operator]()
        expected=format(answer,'f').rstrip('0').rstrip('.') if '.' in format(answer,'f') else str(answer)
    if len(expected)>24:raise ValueError('Use an expression with a finite result of at most 24 digits.')
    return {'left':left,'operator':operator,'right':right,'expected':expected}


def display_number(text):
    if type(text) is not str:raise ValueError('Missing displayed result.')
    # Explicit English UI support. Unknown/localized labels are never guessed.
    match=re.fullmatch(r'(?:Display is )?(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)',text.strip())
    if not match:raise ValueError('Unsupported Calculator display format.')
    return Decimal(match[1].replace(',',''))


def workspace_path(token):
    if type(token) is not str or not re.fullmatch('[a-f0-9]{32}',token):raise ValueError('Invalid workspace ID.')
    return Path(tempfile.gettempdir())/('iris-productivity-'+token)


def relative_path(value, directory=False):
    if directory and value in ('','.') :return '.'
    if type(value) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}(?:/[A-Za-z0-9_-]{1,64}){0,2}(?:\.(?:txt|md))?',value):
        raise ValueError('Use a simple relative path inside the disposable workspace.')
    if not directory and Path(value).suffix.lower() not in ('.txt','.md'):
        raise ValueError('Only .txt and .md files are supported.')
    return value


def snapshot(path):
    with locked_path(path):
        info=path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
            raise ValueError('Only ordinary, single-link disposable files are allowed.')
        if info.st_size>8192:raise ValueError('File exceeds the 8 KiB bound.')
        raw=path.read_bytes()
        text=raw.decode('utf-8-sig').replace('\r\n','\n')
        if text:validated_text(text)
        return {'text':text,'sha256':hashlib.sha256(raw).hexdigest(),'identity':[info.st_dev,info.st_ino,info.st_mtime_ns,info.st_size]}


@dataclass(frozen=True)
class ProductivityPlan:
    id: str
    operation: str
    workspace: str
    payload: str

    def data(self):
        if not re.fullmatch('[a-f0-9]{32}',self.id):raise ValueError('Invalid plan ID.')
        workspace_path(self.workspace)
        data=json.loads(self.payload)
        if type(data) is not dict:raise ValueError('Malformed plan.')
        schemas={'workspace':{'text','source','source_sha256'},
            'note':{'path','before','after','find','replacement','new_workspace'},
            'calculate':{'expression'},'explorer':{'path','previous'},'find':{'name'}}
        if self.operation not in schemas or set(data)!=schemas[self.operation]:raise ValueError('Unregistered action schema.')
        if self.operation=='calculate':arithmetic(data['expression'])
        if self.operation=='workspace':
            validated_text(data['text'])
            if type(data['source']) is not str or type(data['source_sha256']) is not str:raise ValueError('Invalid source.')
        if self.operation=='note':
            relative_path(data['path'])
            if not Path(data['path']).name.startswith(self.workspace+'-'):raise ValueError('Document filename must bind its workspace identity.')
            validated_text(data['after'])
            before=data['before']['text'] if data['before'] else ''
            if before:validated_text(before)
            if type(data['new_workspace']) is not bool or type(data['find']) is not str:raise ValueError('Invalid edit.')
            validated_text(data['replacement'])
            if data['find'] and before.count(data['find'])!=1:raise ValueError('Select one exact, unique text span.')
            if (before.replace(data['find'],data['replacement'],1) if data['find'] else data['replacement'])!=data['after']:
                raise ValueError('Edit does not match approved replacement.')
        if self.operation=='explorer':relative_path(data['path'],True)
        if self.operation=='find' and not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}',data['name']):raise ValueError('Use a filename, not a path or pattern.')
        return data

    def fingerprint(self):self.data();return digest(asdict(self))


def create_root(root):
    with locked_path(root.parent,directory=True):
        root.mkdir(exist_ok=False)
        with locked_path(root,directory=True):(root/'docs').mkdir()


def find_files(root,name):
    found=[];queue=[('.',0)];visited=0
    while queue and visited<30:
        folder,depth=queue.pop(0);visited+=1
        listing=list_files(str(root),folder)
        for item in listing['entries']:
            path=item['name'] if folder=='.' else folder+'/'+item['name']
            if item['type']=='file' and (item['name'].casefold()==name.casefold() or item['name'].casefold().endswith('-'+name.casefold())):
                row=snapshot(root/path)
                found.append({'path':path,'bytes':row['identity'][3],'modified_ns':row['identity'][2],'sha256':row['sha256']})
            elif item['type']=='directory' and depth<2:queue.append((path,depth+1))
        if listing['truncated']:raise ValueError('Directory listing exceeded the inspection bound.')
    if queue:raise ValueError('Workspace search exceeded the directory bound.')
    return found


def execute_plan(plan,approved_digest,backend=None,cancelled=lambda:False):
    if approved_digest!=plan.fingerprint():raise ValueError('Exact plan approval required.')
    data=plan.data();root=workspace_path(plan.workspace);adapter=backend or WindowsAutomation()
    result={'plan_digest':approved_digest,'operation':plan.operation,'mode':adapter.mode,
        'state':'executing','steps':[],'identity':None,'evidence':{},'workspace':str(root)}
    def step(name,operation):
        if cancelled():raise InterruptedError('Cancelled.')
        result['steps'].append({'name':name,'state':'attempted'})
        value=operation()
        result['steps'][-1]['state']='completed'
        if cancelled():raise InterruptedError('Cancelled after step; effects remain.')
        return value
    try:
        if plan.operation=='workspace':
            if data['source']:
                current=read_text(data['source'],'README.md',max_chars=2000)
                if current['truncated'] or hashlib.sha256(current['text'].encode()).hexdigest()!=data['source_sha256']:
                    raise ValueError('Project README changed after preview.')
                if current['text']!=data['text']:raise ValueError('Source content mismatch.')
            step('create disposable workspace',lambda:create_root(root))
            path=root/(plan.workspace+'-README.md')
            with locked_path(root,directory=True):
                def write():
                    with path.open('xb') as f:f.write(data['text'].encode('utf-8'))
                step('copy approved README',write)
                result['evidence']=step('read back README',lambda:snapshot(path))
            result['state']='verified'
        elif plan.operation=='note':
            if data['new_workspace']:step('create disposable workspace',lambda:create_root(root))
            path=root/data['path']
            with locked_path(path.parent,directory=True):
                if data['before'] is None:
                    def blank():
                        with path.open('xb') as f:f.write(b'\xef\xbb\xbf')
                    step('create approved document',blank)
                elif snapshot(path)!=data['before']:raise ValueError('Stale file; create a fresh preview.')
                disk_before=snapshot(path)
                identity=step('launch approved Notepad document',lambda:adapter.open_notepad(path))
                result['identity']=identity
                before=data['before']['text'] if data['before'] else ''
                observed=step('read editor before edit',lambda:adapter.document(identity,path))
                if observed['text']!=before:raise ValueError('Editor and file differ before edit.')
                step('select and replace approved text',lambda:adapter.replace(identity,path,before,data['find'],data['replacement']))
                after=step('read editor after edit',lambda:adapter.document(identity,path))
                if after['text']!=data['after']:raise ValueError('Editor readback mismatch.')
                if snapshot(path)!=disk_before:raise ValueError('File changed externally before Save; refusing overwrite.')
                step('invoke Save in approved Notepad',lambda:adapter.save(identity,path,data['after']))
                saved=None
                for _ in range(10):
                    if cancelled():raise InterruptedError()
                    saved=snapshot(path)
                    if saved['text']==data['after']:break
                    time.sleep(.1)
                result['evidence']={'path':str(path),'file':saved,'editor_sha256':hashlib.sha256(after['text'].encode()).hexdigest()}
                if saved['text']!=data['after']:raise ValueError('Saved file does not match editor.')
                step('verify saved file',lambda:True)
                result['state']='verified'
        elif plan.operation=='calculate':
            expression=arithmetic(data['expression'])
            identity=step('launch new Calculator',adapter.open_calculator);result['identity']=identity
            observed=step('invoke bounded arithmetic buttons',lambda:adapter.calculate(identity,expression['left'],expression['operator'],expression['right']))
            result['evidence']={**expression,**observed}
            if display_number(observed['display'])!=Decimal(expression['expected']):raise ValueError('Displayed result mismatch.')
            step('compare actual display with deterministic arithmetic',lambda:True)
            result['state']='verified'
        elif plan.operation=='explorer':
            target=root/data['path']
            with locked_path(target,directory=True):
                previous=data['previous']
                if previous is not None:
                    if not Path(previous['path']).is_relative_to(root):raise ValueError('Prior Explorer path escaped workspace.')
                observed=step('open or navigate approved folder',lambda:adapter.explorer(target,previous))
                if Path(observed['path'])!=target:raise ValueError('Explorer location mismatch.')
                result['identity']=observed['identity'];result['evidence']=observed
                result['evidence']['listing']=step('inspect bounded folder metadata',lambda:list_files(str(root),data['path']))
                result['state']='verified'
        elif plan.operation=='find':
            with locked_path(root,directory=True):
                result['evidence']={'matches':step('find files and read metadata',lambda:find_files(root,data['name']))}
            result['state']='verified'
    except InterruptedError:
        result['state']='cancelled'
    except (ValueError,OSError,RuntimeError,KeyError,InvalidOperation):
        result['state']='partial' if result['steps'] else 'failed'
    if adapter.mode=='simulation':result['state']='simulated' if result['state']=='verified' else result['state']
    return result


def execute_windows(plan_json,approved_digest):return execute_plan(ProductivityPlan(**json.loads(plan_json)),approved_digest)
def simulate_windows(plan_json,approved_digest):return execute_plan(ProductivityPlan(**json.loads(plan_json)),approved_digest,SimulatedAutomation())


def verify_windows(args,result):
    plan=ProductivityPlan(**json.loads(args['plan_json']));data=plan.data()
    if (type(result) is not dict or result.get('mode')!='real' or result.get('state')!='verified'
            or result.get('plan_digest')!=plan.fingerprint() or args['approved_digest']!=plan.fingerprint()
            or result.get('operation')!=plan.operation or result.get('workspace')!=str(workspace_path(plan.workspace))):return False
    if not result.get('steps') or any(s.get('state')!='completed' for s in result['steps']):return False
    expected_steps={
        'workspace':['create disposable workspace','copy approved README','read back README'],
        'calculate':['launch new Calculator','invoke bounded arithmetic buttons','compare actual display with deterministic arithmetic'],
        'explorer':['open or navigate approved folder','inspect bounded folder metadata'],
        'find':['find files and read metadata']}
    if plan.operation=='note':
        expected_steps['note']=(['create disposable workspace'] if data['new_workspace'] else [])+(['create approved document'] if data['before'] is None else [])+[
            'launch approved Notepad document','read editor before edit','select and replace approved text',
            'read editor after edit','invoke Save in approved Notepad','verify saved file']
    if [s['name'] for s in result['steps']]!=expected_steps[plan.operation]:return False
    root=workspace_path(plan.workspace);e=result['evidence']
    if plan.operation in ('note','workspace'):
        path=root/(data['path'] if plan.operation=='note' else plan.workspace+'-README.md')
        actual=snapshot(path)
        wanted=data['after'] if plan.operation=='note' else data['text']
        if actual['text']!=wanted:return False
        if plan.operation=='workspace':return e==actual
        return e['file']==actual and e['path']==str(path) and e['editor_sha256']==hashlib.sha256(wanted.encode()).hexdigest() and valid_identity(result['identity'])
    if plan.operation=='calculate':
        expected=arithmetic(data['expression'])
        return valid_identity(result['identity']) and all(e[k]==v for k,v in expected.items()) and display_number(e['display'])==Decimal(expected['expected'])
    if plan.operation=='explorer':
        return valid_identity(result['identity']) and e['path']==str(root/data['path']) and e['listing']==list_files(str(root),data['path'])
    return e=={'matches':find_files(root,data['name'])}


def valid_identity(identity):
    return (type(identity) is dict and type(identity.get('pid')) is int and identity['pid']>0
        and type(identity.get('hwnd')) is int and identity['hwnd']>0 and type(identity.get('exe')) is str
        and bool(identity.get('started')))


class ProductivitySession:
    def __init__(self,runtime):
        self.runtime=runtime;self.workspace=None;self.pending=None;self.generation=0
        self.last=None;self.explorer=None;self.phase='Idle';self.awaiting_note=False

    def cancel(self):
        self.generation+=1;self.pending=None;self.awaiting_note=False
        self.phase='Cancellation requested; completed effects may remain.'

    def answer(self,text,actions=()):
        return {'reply':text,'spoken_reply':text.split('\n')[0],'route':'LOCAL','public_context':False,
            'windows_productivity':True,'windows_next':list(actions)}

    def status(self):
        history='No completed Windows workflow this session. Live acceptance pending.'
        if not self.last:
            rows=[r for r in self.runtime.action_history.rows() if r['tool'].startswith('windows_productivity_')]
            if rows:
                row=rows[0]
                history='Historical receipt (not current app state): '+row['id']+'; '+row['tool']+'; '+row['outcome']+'; '+row['verification']
        return self.answer(self.phase+'\n'+(self.last or history))

    def preview(self,operation,data,token=None):
        self.pending=None
        plan=ProductivityPlan(uuid4().hex,operation,token or self.workspace or uuid4().hex,json.dumps(data))
        fingerprint=plan.fingerprint();self.pending=plan;self.phase='Preview ready; no action executed.'
        root=str(workspace_path(plan.workspace))
        descriptions={'workspace':'Create a disposable project copy; original remains read-only.',
            'note':'Open only the uniquely named disposable document; select, replace, Save, and verify editor + disk.',
            'calculate':'Open a new Calculator, invoke fixed arithmetic buttons, and verify its actual display. Existing Calculator sessions must be closed by you.',
            'explorer':'Open/navigate only the approved disposable workspace and verify its actual Shell location.',
            'find':'Find files and inspect metadata only within the disposable workspace (3 levels, 30 directories).'}
        report='REVIEW — '+descriptions[operation]+'\nWorkspace: '+root+'\nExact data: '+json.dumps(data,ensure_ascii=True)
        report+='\nNo model authority, global keystrokes or clipboard access. Cancel stops future work; files/windows may remain. Live Windows acceptance pending.'
        return self.answer(report,[{'label':'Review and run this action','command':'/windows confirm '+plan.id+' '+fingerprint}])

    def confirm(self,value):
        plan=self.pending
        if plan is None or value!=plan.id+' '+plan.fingerprint():raise ValueError('Stale preview. Create a new one.')
        self.pending=None;generation=self.generation
        stopped=lambda:self.generation!=generation or self.runtime._closed
        registry=ToolRegistry()
        spec=ToolSpec('windows_productivity_'+plan.operation,'Exact Windows productivity plan: '+plan.operation,
            AuthorityLevel.YELLOW,False,('Approved file or application actions; partial effects may remain',),
            ('windows.productivity',),75,
            (ToolArgument('plan_json','Immutable typed plan and exact target data',ArgumentType.STRING),
             ToolArgument('approved_digest','Host-bound plan digest',ArgumentType.STRING)),False)
        registry.register(spec,execute_windows,verify=verify_windows)
        executor=ToolExecutor(registry);executor.observer=self.runtime.action_history
        self.runtime.action_history.register(executor.specifications())
        self.phase='Waiting for your exact action approval, then executing bounded steps.'
        def approve(operation):
            approval=self.runtime._tool_approval(operation,cancelled=stopped)
            if approval.approved and not stopped():
                self.phase='Executing approved '+plan.operation+' in '+str(workspace_path(plan.workspace))+'. Cancel remains available. Step evidence appears with the final receipt.'
            return approval
        result=executor.execute(ToolCall(spec.name,{'plan_json':json.dumps(asdict(plan)),
            'approved_digest':plan.fingerprint()},RequestOrigin.USER),
            authority=AuthorityContext(permissions=frozenset({'windows.productivity'})),
            approve=approve,cancelled=stopped,
            require_audit=True,correlation_id=plan.id)
        supported=(not stopped() and result.status==ResultStatus.SUCCESS and result_summary(result,self.runtime.action_history)[1]['supported'])
        lines=[('Verified at observation time.' if supported else 'Not verified. Effects may remain; do not retry automatically.'),
            'Operation: '+plan.operation,'Receipt: '+str(result.receipt_id),'Workspace: '+str(workspace_path(plan.workspace))]
        value=result.value if type(result.value) is dict else {}
        for row in value.get('steps',[]):lines.append(row['name']+': '+row['state'])
        if value.get('identity'):lines.append('Application identity: '+json.dumps(value['identity']))
        if supported:
            if plan.operation in ('workspace','note'):self.workspace=plan.workspace
            if plan.operation=='calculate':lines.append('Displayed: '+value['evidence']['display']+'; expected: '+value['evidence']['expected'])
            if plan.operation=='explorer':self.explorer={k:value['evidence'][k] for k in ('path','identity')}
            if plan.operation=='find':lines.append('Verified file metadata: '+json.dumps(value['evidence']['matches']))
            if plan.operation=='note':lines.append('Saved file: '+value['evidence']['path']+'; SHA-256: '+value['evidence']['file']['sha256'])
        self.last='\n'.join(lines);self.phase='Finished' if supported else 'Stopped — review the partial outcome'
        actions=[]
        if supported and plan.operation in ('workspace','note','explorer','find'):
            actions=[{'label':'Open disposable project folder','command':'/windows open .'},
                {'label':'Find README in disposable project','command':'/windows find README.md'}]
        return self.answer(self.last,actions)

    def command(self,text):
        if text.startswith('/windows confirm '):return self.confirm(text[len('/windows confirm '):])
        if text in ('/windows','/windows status'):return self.status()
        if text=='/windows demo':
            return self.preview('workspace',{'text':'# Disposable IRIS project\nTODO: review this note.\n','source':'','source_sha256':''},uuid4().hex)
        if text=='/windows project':
            project=self.runtime._project_assistant
            if project is None or project.root is None:raise ValueError('Select your project in Projects first.')
            report=project.inspect(['README.md'])
            if project.report is None or project.result is None or not result_summary(project.result,self.runtime.action_history)[1]['supported']:
                return self.answer('Project inspection was not verified; no copy prepared.\n'+report)
            source=read_text(str(project.root),'README.md',max_chars=2000)
            if source['truncated']:raise ValueError('README is larger than the pilot bound; use a small disposable project.')
            return self.preview('workspace',{'text':source['text'],'source':str(project.root),
                'source_sha256':hashlib.sha256(source['text'].encode()).hexdigest()},uuid4().hex)
        if text.startswith('/windows calculate '):
            expression=text[len('/windows calculate '):];arithmetic(expression)
            return self.preview('calculate',{'expression':expression})
        if text.startswith('/windows note '):
            self.pending=None
            value=json.loads(text[len('/windows note '):])
            if type(value) is str:value={'text':value}
            if type(value) is not dict or set(value)-{'text','file','find','replacement'}:raise ValueError('Invalid note request.')
            token=self.workspace or uuid4().hex;root=workspace_path(token)
            filename=relative_path(value.get('file','note.txt'))
            if '/' in filename:raise ValueError('Notes are created at the disposable workspace root.')
            filename=token+'-'+filename
            path=root/filename
            before=snapshot(path) if path.exists() else None
            find=value.get('find','');replacement=value.get('replacement',value.get('text',''))
            prior=before['text'] if before else ''
            after=prior.replace(find,replacement,1) if find else replacement
            return self.preview('note',{'path':filename,'before':before,'after':after,'find':find,
                'replacement':replacement,'new_workspace':self.workspace is None},token)
        if text.startswith('/windows open '):
            if not self.workspace:raise ValueError('Create a disposable workspace or prepare your selected project copy first.')
            folder=text[len('/windows open '):];relative_path(folder,True)
            return self.preview('explorer',{'path':folder,'previous':self.explorer})
        if text.startswith('/windows find '):
            if not self.workspace:raise ValueError('Create a disposable workspace or prepare your selected project copy first.')
            return self.preview('find',{'name':text[len('/windows find '):]})
        raise ValueError('Unknown Windows workflow.')

    def route(self,text,mode):
        plain=text.lower().strip().rstrip('.!?')
        command=text if text.startswith('/windows') else None
        if plain=='what did you just do':return self.status()
        if plain in ('open my project folder','open the project folder'):command='/windows open .'
        if plain in ('find the readme in this project','find the readme in my project'):command='/windows find README.md'
        if plain.startswith('calculate '):command='/windows calculate '+text[10:]
        match=re.fullmatch(r'(?is)open notepad and write this down[.:]?\s*(.*)',text.strip())
        if match:
            content=match[1].lstrip(': ').strip()
            if not content:
                if mode!='auto':return self.answer('Windows workflows require automatic mode; no model was contacted.')
                self.awaiting_note=True
                return self.answer('What would you like me to write in the disposable note? Your next message will be previewed before approval.')
            command='/windows note '+json.dumps(content)
        elif self.awaiting_note and not command and not text.startswith('/'):
            command='/windows note '+json.dumps(text);self.awaiting_note=False
        if command is None:return None
        if mode!='auto':return self.answer('Windows workflows require automatic mode; no model was contacted.')
        try:return self.command(command)
        except (ValueError,OSError,RuntimeError,KeyError,TypeError):
            self.pending=None
            return self.answer('Workflow could not be prepared or verified. Check the disposable workspace, bounded input and current target. No verified completion is claimed. Use Create demo workspace to start safely, or prepare the selected project README copy.')
