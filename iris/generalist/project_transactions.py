"""Exact multi-file changes published only as new disposable projects."""
from datetime import datetime, timezone
from functools import partial
import hashlib
import json
import os
from pathlib import Path
import re
from uuid import uuid4

from iris.generalist.project_execution import snapshot, locked_directory, digest
from iris.generalist.project_assistant import selected_root, metadata
from iris.tools.workspace import _safe_parts, _is_hidden_or_credential
from iris.tools import (ToolRegistry, ToolExecutor, ToolSpec, ToolArgument, ArgumentType,
    AuthorityContext, AuthorityLevel, ToolCall, RequestOrigin, ResultStatus)
from iris.tools.evidence import result_summary, argument_digest, EvidenceClaim, assess


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)


def identifier(value):
    if type(value) is not str or not re.fullmatch('[a-f0-9]{32}', value):
        raise ValueError('Use a complete transaction identity.')
    return value


def relative(value):
    parts = _safe_parts(value)
    if not parts or len(parts)>8 or any(_is_hidden_or_credential(p) for p in parts):
        raise ValueError('Use a bounded visible file path.')
    return '/'.join(parts)


def load_json(root, name, limit=160000):
    from iris.generalist.continuity import unique_pairs
    return json.loads(metadata(Path(root), tuple(name.split('/')), limit), object_pairs_hook=unique_pairs)


def write_new(root, name, value):
    parts = _safe_parts(name)
    parent=Path(root)
    # Hold each ancestor while creating/checking descendants; never follow reparse points.
    from contextlib import ExitStack
    with ExitStack() as locks:
        locks.enter_context(locked_directory(parent))
        for part in parts[:-1]:
            parent=parent/part;parent.mkdir(exist_ok=True)
            locks.enter_context(locked_directory(parent))
        with open(parent/parts[-1], 'xb') as file:
            file.write(value);file.flush();os.fsync(file.fileno())


def journal(root, state, files=None):
    value={'state':state,'time':datetime.now(timezone.utc).isoformat(),'files':files or []}
    write_new(root, 'events/'+uuid4().hex+'.json', wire(value).encode())


def validate_plan(plan):
    if type(plan) is not dict or set(plan)!={'version','id','root','destination','changes'} or type(plan['version']) is not int or plan['version']!=1:
        raise ValueError('Invalid transaction schema.')
    identifier(plan['id'])
    if type(plan['destination']) is not str or not Path(plan['destination']).is_absolute():
        raise ValueError('Invalid disposable destination.')
    if type(plan['root']) is not str or not Path(plan['root']).is_absolute():
        raise ValueError('Invalid original project.')
    if type(plan['changes']) is not list or not 1<=len(plan['changes'])<=5 or len(wire(plan))>120000:
        raise ValueError('Select one to five bounded changes.')
    seen=[]
    from iris.memory.redaction import contains_secret
    for change in plan['changes']:
        if type(change) is not dict or set(change)!={'operation','source','replacement'} or change['operation']!='replace':
            raise ValueError('Only existing-file replacements are supported.')
        source=change['source']
        if type(source) is not dict or set(source)!={'text','sha256','identity','path'}:
            raise ValueError('Missing exact source observation.')
        path=relative(source['path'])
        if path!=source['path'] or any(path.casefold()==p or path.casefold().startswith(p+'/') or p.startswith(path.casefold()+'/') for p in seen):
            raise ValueError('Duplicate or overlapping paths.')
        seen.append(path.casefold())
        if (type(source['text']) is not str or len(source['text'])>8000 or not re.fullmatch('[a-f0-9]{64}',source['sha256'])
                or type(source['identity']) is not list or len(source['identity'])!=2 or any(type(n) is not int for n in source['identity'])
                or type(change['replacement']) is not str or len(change['replacement'])>8000):
            raise ValueError('Invalid bounded content or identity.')
        if '\r' in change['replacement'] or '\x00' in change['replacement'] or contains_secret(change['replacement']):
            raise ValueError('Use ordinary UTF-8 text with LF newlines and no credentials.')
        change['replacement'].encode('utf8')
    return plan


def exact_tree(root, plan):
    expected={change['source']['path'] for change in plan['changes']}
    directories=set()
    for path in expected:
        parts=path.split('/')
        directories.update('/'.join(parts[:i]) for i in range(1,len(parts)))
    found=set();pending=[('',Path(root))];count=0
    while pending:
        prefix,directory=pending.pop()
        with locked_directory(directory):
            with os.scandir(directory) as entries:
                for entry in entries:
                    count+=1
                    if count>50:raise ValueError('Unexpected output tree size.')
                    path=(prefix+'/' if prefix else '')+entry.name
                    info=entry.stat(follow_symlinks=False)
                    if entry.is_symlink() or getattr(info,'st_file_attributes',0)&0x400:
                        raise ValueError('Redirected output target.')
                    if entry.is_dir(follow_symlinks=False):
                        if path not in directories:raise ValueError('Unapproved output directory.')
                        pending.append((path,Path(entry.path)))
                    else:
                        if path not in expected:raise ValueError('Unapproved output file; preserve it for review.')
                        found.add(path)
    if found!=expected:raise ValueError('Transaction output is incomplete.')


def observe_files(root, plan, *, exact=True):
    exact_tree(root,plan)
    rows=[]
    for change in plan['changes']:
        item=snapshot(root,change['source']['path'])
        if exact and item['text']!=change['replacement']:
            raise ValueError('Disposable output differs from the approved change.')
        rows.append({k:item[k] for k in ('path','sha256','identity')})
    return rows


def apply_transaction(parent, payload):
    plan=validate_plan(json.loads(payload));parent=Path(parent)
    if plan['destination']!=str(parent/plan['id']/'project'):raise ValueError('Destination approval mismatch.')
    # Validate every source before creating any transaction file.
    for change in plan['changes']:
        if snapshot(plan['root'],change['source']['path'])!=change['source']:
            raise ValueError('A source changed; nothing applied.')
    root=parent/plan['id']
    with locked_directory(parent):root.mkdir()
    write_new(root,'manifest.json',payload.encode())
    journal(root,'staging')
    stage=root/'stage'
    with locked_directory(root):stage.mkdir()
    try:
        for change in plan['changes']:
            write_new(stage,change['source']['path'],change['replacement'].encode())
            journal(root,'staging',[{'path':change['source']['path'],'state':'staged'}])
        observe_files(stage,plan)
        journal(root,'ready_to_publish')
        # Windows rename does not replace an existing target. Sources are never edited.
        with locked_directory(root):os.rename(stage,root/'project')
        rows=observe_files(root/'project',plan)
        journal(root,'applied',rows)
        return {'id':plan['id'],'state':'applied','files':rows,'tests_executed':False,'source_modified':False}
    except Exception:
        try:journal(root,'interrupted_or_partial')
        except OSError:pass
        raise


def verify_apply(parent, arguments, value):
    plan=validate_plan(json.loads(arguments['payload']))
    if plan['destination']!=str(Path(parent)/plan['id']/'project'):return False
    expected={'id':plan['id'],'state':'applied','files':observe_files(Path(parent)/plan['id']/'project',plan),
              'tests_executed':False,'source_modified':False}
    return wire(value)==wire(expected)


def recover_transaction(parent,payload):
    recovery=json.loads(payload);plan=validate_plan(recovery['plan'])
    root=Path(parent)/plan['id']
    if plan['destination']!=str(root/'project'):raise ValueError('Recovery destination mismatch.')
    if recovery['location'] not in ('stage','project'):
        raise ValueError('Invalid recovery location.')
    source=root/recovery['location']
    if observe_files(source,plan)!=recovery['files']:
        raise ValueError('Concurrent changes prevent safe recovery; preserve all data.')
    if recovery['location']=='stage':
        with locked_directory(root):os.rename(source,root/'project')
    rows=observe_files(root/'project',plan)
    journal(root,'recovered',rows)
    return {'id':plan['id'],'state':'applied','files':rows,'tests_executed':False,'source_modified':False}


def verify_recovery(parent,arguments,value):
    return verify_apply(parent,{'payload':wire(json.loads(arguments['payload'])['plan'])},value)


class ProjectTransactions:
    def __init__(self, assistant):
        self.assistant=assistant;self.pending=None;self.pending_test=None;self.pending_recovery=None

    @property
    def runtime(self):return self.assistant.runtime

    @property
    def parent(self):return self.runtime.data_dir/'project-transactions'

    def invalidate(self):
        self.assistant.suggested_check=None
        self.pending=None;self.pending_test=None;self.pending_recovery=None

    def preview(self,value):
        self.invalidate();a=self.assistant
        if a.root is None or a.report is None or a.cancelled:
            raise ValueError('Select and inspect permitted files first.')
        if type(value) is not list or not 1<=len(value)<=5:
            raise ValueError('Supply one to five existing-file replacements.')
        changes=[]
        for item in value:
            if type(item) is not dict or set(item)!={'path','base_sha256','replacement'}:
                raise ValueError('Provide exact path, base_sha256 and replacement for each file.')
            path=relative(item['path'])
            observed=next((s for s in a.report['sources'] if s['path']==path and not s['truncated']),None)
            source=snapshot(a.root,path)
            if observed is None or observed['sha256']!=item['base_sha256'] or hashlib.sha256(source['text'].encode()).hexdigest()!=item['base_sha256']:
                raise ValueError('Use complete inspected files at their current revision.')
            changes.append({'operation':'replace','source':source,'replacement':item['replacement']})
        identity=uuid4().hex
        plan=validate_plan({'version':1,'id':identity,'root':str(a.root),'destination':str(self.parent/identity/'project'),'changes':changes})
        self.pending=plan
        import difflib
        lines=['PROPOSED multi-file disposable transaction '+plan['id'],
            'Original source is read-only. All files are validated before staging; a new project is published together. Tests need separate approval.']
        for change in changes:
            source=change['source'];lines.append('REPLACE '+source['path']+'; original SHA-256 '+source['sha256'])
            lines.extend(difflib.unified_diff(source['text'].splitlines(True),change['replacement'].splitlines(True),fromfile=source['path'],tofile='disposable/'+source['path']))
        lines.append('Exact destination: '+plan['destination'])
        lines.append('Apply: /assist apply-transaction '+plan['id']+' '+digest(plan))
        return '\n'.join(lines)

    def _execute(self, name, description, payload, handler, verifier, correlation):
        registry=ToolRegistry()
        registry.register(ToolSpec(name,description,AuthorityLevel.YELLOW,False,
            ('Creates or publishes bounded disposable transaction artifacts; partial data is retained.',),
            ('project.transaction',),25,(ToolArgument('payload','Exact transaction or test configuration',ArgumentType.STRING),),True),
            handler,verify=verifier)
        executor=ToolExecutor(registry);executor.observer=self.runtime.action_history
        self.runtime.action_history.register(executor.specifications())
        return executor.execute(ToolCall(name,{'payload':payload},RequestOrigin.USER),
            authority=AuthorityContext(permissions=frozenset({'project.transaction'})),
            approve=lambda plan:self.runtime._tool_approval(plan,cancelled=lambda:self.assistant.cancelled or self.runtime._closed),
            cancelled=lambda:self.assistant.cancelled or self.runtime._closed,require_audit=True,correlation_id=correlation)

    def apply(self, identity, fingerprint):
        plan=self.pending
        if plan is None or plan['id']!=identity or digest(plan)!=fingerprint or str(self.assistant.root)!=plan['root']:
            raise ValueError('No exact active transaction proposal.')
        self.pending=None
        with locked_directory(self.runtime.data_dir):self.parent.mkdir(exist_ok=True)
        result=self._execute('project_transaction_apply','Apply exact multi-file replacements in a new disposable project; tests not authorized',
            wire(plan),partial(apply_transaction,str(self.parent)),partial(verify_apply,str(self.parent)),identity+':apply')
        if not result_summary(result,self.runtime.action_history)[1]['supported']:
            return 'Transaction not verified. Partial staging may remain; no automatic retry. /assist transaction-status '+identity
        checkpoint=self._checkpoint(identity,'Applied '+str(len(plan['changes']))+' files; tests not run. Receipt '+result.receipt_id)
        return 'APPLIED to disposable project. Tests not executed.\n'+wire(result.value)+'\nReceipt: '+result.receipt_id+'\nCheckpoint: '+str(checkpoint)+'\nUse /assist test-preview '+identity+' <configuration JSON>.'

    def _plan(self, identity):
        identifier(identity)
        plan=validate_plan(load_json(self.parent/identity,'manifest.json'))
        if plan['id']!=identity or plan['destination']!=str(self.parent/identity/'project'):raise ValueError('Transaction identity or destination mismatch.')
        return plan

    def _receipt(self, name, payload, correlation, *, approved_only=False, value=None):
        wanted=argument_digest(name,{'payload':payload})
        for row in self.runtime.action_history.rows():
            if row.get('tool')!=name or row.get('argument_digest')!=wanted or row.get('correlation_id')!=correlation or row.get('approval')!='approved':continue
            if approved_only:return row
            claim=EvidenceClaim(row['id'],row['execution_id'],name,wanted,correlation)
            if assess(claim,self.runtime.action_history.rows(),historical=True)['supported']:
                if value is None or row.get('components',{}).get('result_sha256')==digest(value):return row
        return None

    def status(self, identity):
        plan=self._plan(identity);root=self.parent/identity
        lines=['Transaction '+identity+'; original project '+plan['root']]
        try:
            rows=observe_files(root/'project',plan)
            supported=self._applied_receipt(plan,rows)
            lines.append('APPLIED with matching host receipt.' if supported else 'Files match journal-listed contents; completion receipt unavailable. Explicit recovery required.')
            lines.extend(item['path']+': present, SHA-256 '+item['sha256'] for item in rows)
        except (ValueError,OSError):
            lines.append('INTERRUPTED, PARTIAL OR CHANGED: no completed transaction is assumed. Existing files are preserved.')
            for change in plan['changes']:
                path=change['source']['path']
                found=False
                for location in ('project','stage'):
                    try:item=snapshot(root/location,path);lines.append(path+': '+location+' SHA-256 '+item['sha256']);found=True
                    except (ValueError,OSError):pass
                if not found:lines.append(path+': unavailable')
        lines.append('Tests are not inferred from application. Use a fresh test preview; historical approvals never resume work.')
        return '\n'.join(lines)

    def recovery_preview(self,identity):
        self.pending_recovery=None
        plan=self._plan(identity)
        if not self._receipt('project_transaction_apply',wire(plan),identity+':apply',approved_only=True):
            raise ValueError('No matching original host approval; journal alone grants no authority.')
        root=self.parent/identity;location='project' if (root/'project').exists() else 'stage'
        files=observe_files(root/location,plan)
        value={'plan':plan,'location':location,'files':files}
        self.pending_recovery=value
        return 'RECOVERY PREVIEW: validate all exact staged files and publish only if destination is absent, or reverify existing published files. No overwrite, rollback deletion or tests.\n'+wire(files)+'\nRecover: /assist recover-transaction '+identity+' '+digest(value)

    def recover(self,identity,fingerprint):
        value=self.pending_recovery
        if value is None or value['plan']['id']!=identity or digest(value)!=fingerprint:raise ValueError('No exact recovery preview.')
        self.pending_recovery=None
        result=self._execute('project_transaction_recover','Recover only the exact complete staged transaction; preserve conflicting or partial data',wire(value),
            partial(recover_transaction,str(self.parent)),partial(verify_recovery,str(self.parent)),identity+':recover')
        if not result_summary(result,self.runtime.action_history)[1]['supported']:return 'Recovery not verified. All existing data retained; no automatic retry.'
        self._checkpoint(identity,'Recovered applied copy; tests not run. Receipt '+result.receipt_id)
        return 'RECOVERED: '+wire(result.value)+'\nReceipt: '+result.receipt_id

    def _checkpoint(self,identity,description):
        try:
            record=self.runtime._project_store().create('Transaction '+identity[:8],
                'Historical '+identity+'. '+description+'. No directory selection or execution authority restored.')
            self.runtime.working_context.select_local_project(record['id'],record['revision'])
            return record['id']
        except (ValueError,OSError,RuntimeError):return None

    def _applied_receipt(self,plan,rows):
        identity=plan['id']
        receipt=self._receipt('project_transaction_apply',wire(plan),identity+':apply')
        if receipt:return receipt
        for location in ('stage','project'):
            receipt=self._receipt('project_transaction_recover',wire({'plan':plan,'location':location,'files':rows}),identity+':recover')
            if receipt:return receipt
        return None

    def test_preview(self,identity,config):
        self.pending_test=None
        from iris.generalist.project_test_runner import configuration,worker_identity
        plan=self._plan(identity);rows=observe_files(self.parent/identity/'project',plan)
        if not self._applied_receipt(plan,rows):raise ValueError('Recover a transaction with a matching host receipt first.')
        if self.assistant.root is not None and str(self.assistant.root)!=plan['root']:
            raise ValueError('Selected project differs from this transaction; deselect before explicitly choosing it.')
        config=configuration(config,[r['path'] for r in rows])
        request={'transaction':identity,'run':uuid4().hex,'manifest_digest':digest(plan),'revision':rows,
            'configuration':config,'runner':worker_identity(),'cwd':str(self.parent/identity/'project')}
        self.pending_test=request
        return ('TEST PREVIEW: trusted offline fixture, not arbitrary project code or a security sandbox. '
            'No package installation or network. Exact executable, argv, revision and configuration:\n'+wire(request)
            +'\nWorking directory: '+str(self.parent/identity/'project')
            +'\nRun approved check: /assist run-test '+request['run']+' '+digest(request))

    def test(self,run,fingerprint):
        from iris.generalist.project_test_runner import run_test,verify_test
        request=self.pending_test
        if request is None or request['run']!=run or digest(request)!=fingerprint:
            raise ValueError('No exact test preview.')
        self.pending_test=None
        identity=request['transaction']
        result=self._execute('project_transaction_test','Run separately approved fixed offline checks on the exact disposable revision',wire(request),
            partial(run_test,str(self.parent)),partial(verify_test,str(self.parent)),identity+':test:'+run)
        if not result_summary(result,self.runtime.action_history)[1]['supported']:
            return 'Test not verified or cancelled. No passing result is assumed. Artifacts may be partial; no automatic retry.'
        value=result.value
        checkpoint=self._checkpoint(identity,'Test '+run+' state '+value['state']+'; revision '+digest(request['revision'])+'; receipt '+result.receipt_id)
        return ('TEST '+value['state'].upper()+'; exact revision '+digest(request['revision'])
            +'\nExit status: '+str(value['process']['exit_code'])+'\nstdout:\n'+value['process']['stdout']
            +'\nstderr:\n'+value['process']['stderr']+'\nReceipt: '+result.receipt_id+'\nCheckpoint: '+str(checkpoint))

    def test_status(self,identity,run):
        identifier(identity);identifier(run)
        from iris.generalist.project_test_runner import verify_test
        artifacts=self.parent/identity/'runs'/run
        request=load_json(artifacts,'request.json');value=load_json(artifacts,'result.json')
        if request.get('transaction')!=identity or request.get('run')!=run:
            raise ValueError('Test identity mismatch.')
        receipt=self._receipt('project_transaction_test',wire(request),identity+':test:'+run,value=value)
        try:verified=verify_test(str(self.parent),{'payload':wire(request)},value)
        except (ValueError,OSError,RuntimeError):verified=False
        if receipt is None or not verified:
            return 'STALE OR UNVERIFIED: this stored result does not verify the current revision. No test is resumed.'
        return 'HISTORICAL TEST '+value['state'].upper()+'; exact files still match. Receipt: '+receipt['id']+'\nstdout:\n'+value['process']['stdout']+'\nstderr:\n'+value['process']['stderr']+'\nNo execution or authority was resumed.'
