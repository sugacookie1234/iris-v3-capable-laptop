"""Approved copy-edit-check workflow. Never executes project code or writes sources."""
from contextlib import contextmanager
from functools import partial
import ast
import hashlib
import json
import os
from pathlib import Path
import stat
from uuid import uuid4

from iris.generalist.project_assistant import selected_root
from iris.tools.workspace import read_text, _safe_parts, _open_file
from iris.tools import (ToolRegistry, ToolExecutor, ToolSpec, ToolArgument, ArgumentType,
    AuthorityContext, AuthorityLevel, ToolCall, RequestOrigin, ResultStatus)
from iris.tools.evidence import result_summary


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def checks(text, suite):
    """Fixed trusted checks. No exec/import/eval of project contents, no network."""
    if type(suite) is not dict or suite.get('name') not in ('json-equals', 'python-syntax'):
        raise ValueError('Choose json-equals or python-syntax.')
    if suite['name'] == 'json-equals':
        if set(suite) != {'name', 'expected'} or len(json.dumps(suite)) > 8000:
            raise ValueError('Provide bounded exact JSON expectations.')
        try:
            value = json.loads(text)
            # JSON canonical equality keeps bool distinct from number.
            passed = json.dumps(value, sort_keys=True) == json.dumps(suite['expected'], sort_keys=True)
        except (ValueError, RecursionError):
            passed = False
    else:
        if set(suite) != {'name'}:
            raise ValueError('python-syntax takes no command arguments.')
        try:
            ast.parse(text)
            passed = True
        except (ValueError, SyntaxError, RecursionError):
            passed = False
    return {'name': suite['name'], 'passed': passed, 'exit_code': 0 if passed else 1,
            'project_code_executed': False, 'network_used': False}


def snapshot(root, path):
    text = read_text(str(selected_root(root)), path, max_chars=8000)
    if text['truncated']:
        raise ValueError('Complete bounded files only.')
    fd = _open_file(Path(root), _safe_parts(path))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 32768:
            raise ValueError('Ordinary single-link bounded files only.')
        raw = os.read(fd, 32769)
        if raw.decode('utf8').replace('\r\n', '\n') != text['text']:
            raise ValueError('Source changed during observation.')
        return {'text': text['text'], 'sha256': hashlib.sha256(raw).hexdigest(),
                'identity': [info.st_dev, info.st_ino], 'path': path}
    finally:
        os.close(fd)


@contextmanager
def locked_directory(path):
    # Writes are Windows-only until a descriptor-relative POSIX writer is reviewed.
    if os.name != 'nt':
        raise OSError('Disposable writing currently requires Windows locked paths.')
    from iris.tools.windows_paths import locked_path
    with locked_path(selected_root(path), directory=True):
        yield


def run_copy(root, output_parent, proposal):
    plan = json.loads(proposal)
    if snapshot(root, plan['source']['path']) != plan['source']:
        raise ValueError('Source identity or contents changed after approval.')
    parent = Path(output_parent)
    target = parent / plan['id']
    # Exclusive creation consumes this operation identity even after interruption.
    # No retry may overwrite a partially completed output.
    with locked_directory(parent):
        target.mkdir()
        with locked_directory(target):
            before = plan['source']['text']
            name = Path(plan['source']['path']).name
            # Create the approved copy, then apply through an exclusive descriptor.
            with open(target / name, 'x+b') as file:
                file.write(before.encode('utf8')); file.flush(); os.fsync(file.fileno())
                file.seek(0); file.write(plan['replacement'].encode('utf8')); file.truncate()
                file.flush(); os.fsync(file.fileno())
            observed = snapshot(target, name)
            test = checks(observed['text'], plan['test'])
    return {'operation': plan['id'], 'output': str(target), 'path': name,
            'after_sha256': observed['sha256'], 'applied': True, 'test': test,
            'state': 'verified' if test['passed'] else 'failed', 'source_modified': False}


def verify_copy(output_parent, arguments, result):
    plan = json.loads(arguments['proposal'])
    if type(result) is not dict:
        return False
    target = Path(output_parent) / plan['id']
    name = Path(plan['source']['path']).name
    observed = snapshot(target, name)
    test = checks(observed['text'], plan['test'])
    expected = {'operation': plan['id'], 'output': str(target), 'path': name,
        'after_sha256': hashlib.sha256(plan['replacement'].encode()).hexdigest(),
        'applied': True, 'test': test, 'state': 'verified' if test['passed'] else 'failed',
        'source_modified': False}
    return observed['text'] == plan['replacement'] and json.dumps(result, sort_keys=True) == json.dumps(expected, sort_keys=True)


class ProjectExecution:
    def __init__(self, assistant):
        self.assistant = assistant
        self.proposal = None
        self.state = 'idle'
        self.result = None
        self.checkpoint_id = None

    def preview(self, suite):
        self.proposal = None
        assistant = self.assistant
        patch = assistant.patch
        if patch is None or assistant.report is None or assistant.cancelled:
            raise ValueError('Inspect and prepare an exact patch first.')
        value = patch['value']
        source = snapshot(assistant.root, value['path'])
        if hashlib.sha256(source['text'].encode()).hexdigest() != value['base_sha256']:
            raise ValueError('Patch base changed.')
        # Validate the registry arguments without claiming a test was executed.
        checks('', suite)
        from iris.memory.redaction import contains_secret
        if contains_secret(suite):
            raise ValueError('Credential-like expectations are not allowed.')
        plan = {'id': uuid4().hex, 'root': str(assistant.root), 'source': source,
                'replacement': value['replacement'], 'test': suite, 'patch_id': patch['id']}
        self.proposal = plan
        self.state = 'proposed'
        import difflib
        diff = ''.join(difflib.unified_diff(source['text'].splitlines(True), value['replacement'].splitlines(True), fromfile=value['path'], tofile='disposable/'+Path(value['path']).name))
        return ('PROPOSED: copy one inspected file to a new disposable workspace, apply the exact change, '
            'and run a fixed offline check. Original project remains read-only. No project scripts or shell commands. '
            'A private pending checkpoint is saved before execution; it cannot resume automatically.\n'
            + diff + '\nExact test: '+json.dumps(suite, sort_keys=True)
            + '\nExecute: /assist execute '+plan['id']+' '+digest(plan))

    def execute(self, identifier, fingerprint):
        a = self.assistant
        plan = self.proposal
        if (plan is None or plan['id'] != identifier or digest(plan) != fingerprint
                or a.cancelled or str(a.root) != plan['root'] or a.patch is None
                or a.patch['id'] != plan['patch_id']):
            raise ValueError('No exact active execution proposal.')
        self.proposal = None  # consumed before approval; never automatically retried
        runtime = a.runtime
        parent = runtime.data_dir / 'disposable-projects'
        # Creating this empty host-owned directory grants no source-write authority.
        with locked_directory(runtime.data_dir):
            parent.mkdir(exist_ok=True)
        registry = ToolRegistry()
        registry.register(ToolSpec('project_copy_edit_check',
            'Copy one inspected file, apply exact patch and run fixed offline checks; save private execution checkpoint',
            AuthorityLevel.YELLOW, False, ('Creates one disposable project copy; retains partial output on failure.',),
            ('project.disposable.execute',), 15,
            (ToolArgument('proposal', 'Exact source, replacement and fixed check', ArgumentType.STRING),), True),
            partial(run_copy, plan['root'], str(parent)), verify=partial(verify_copy, str(parent)))
        executor = ToolExecutor(registry); executor.observer = runtime.action_history
        runtime.action_history.register(executor.specifications())
        self.state = 'awaiting approval'
        def approve(execution):
            approval = runtime._tool_approval(execution, cancelled=lambda: a.cancelled or runtime._closed)
            if approval.approved and not a.cancelled and not runtime._closed:
                saved = runtime._project_store().create('Execution '+plan['id'][:8],
                    'Pending or interrupted disposable execution '+plan['id']+'. Outcome unknown. No automatic resume. Receipt lookup required; fresh approval for any new work.')
                self.checkpoint_id = saved['id']
                runtime.working_context.select_local_project(saved['id'], saved['revision'])
                self.state = 'executing'
            return approval
        result = executor.execute(ToolCall('project_copy_edit_check', {'proposal': json.dumps(plan)}, RequestOrigin.USER),
            authority=AuthorityContext(permissions=frozenset({'project.disposable.execute'})), approve=approve,
            cancelled=lambda: a.cancelled or runtime._closed, require_audit=True, correlation_id=plan['id'])
        self.result = result
        supported = result.status == ResultStatus.SUCCESS and result_summary(result, runtime.action_history)[1]['supported']
        if not supported:
            self.state = 'cancelled' if a.cancelled or runtime._closed else 'failed'
            return (self.state.upper()+': execution did not produce verified evidence. Partial disposable output may remain; '
                'do not retry automatically. Source writes unavailable. Receipt: '+str(result.receipt_id)
                +' Pending checkpoint: '+str(self.checkpoint_id))
        self.state = result.value['state']
        message = (self.state.upper()+': applied to disposable copy: yes. Fixed checks passed: '
            +str(result.value['test']['passed'])+'. Source modified: no.\nOutput: '+result.value['output']
            +'\nReceipt: '+result.receipt_id+'\nSHA-256: '+result.value['after_sha256'])
        # An approved result checkpoint records only status/hash/receipt, never source text.
        summary = ('Historical disposable execution '+plan['id']+'; state '+self.state
            +'; applied yes; fixed test '+plan['test']['name']+' passed '+str(result.value['test']['passed'])
            +'; SHA256 '+result.value['after_sha256']+'; receipt '+result.receipt_id
            +'. Original source unchanged by this operation. No authority restored.')
        try:
            saved = runtime._project_store().create('Result '+plan['id'][:8], summary)
            self.checkpoint_id = saved['id']
            runtime.working_context.select_local_project(saved['id'], saved['revision'])
            message += '\nHistorical checkpoint: '+saved['id']
        except (ValueError, OSError, RuntimeError):
            message += '\nResult checkpoint unavailable; pending checkpoint remains uncertain. Do not repeat execution.'
        return message
