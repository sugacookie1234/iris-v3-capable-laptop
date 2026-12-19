"""Separately approved, revision-bound trusted fixture runner."""
import hashlib
import json
import os
from pathlib import Path
import sys

from iris.generalist.project_assistant import metadata
from iris.generalist.project_execution import snapshot, checks, locked_directory, digest
from iris.generalist.project_transactions import wire, identifier, load_json, write_new, observe_files, validate_plan
from iris.tools.limited_process import run_limited


def worker_identity():
    worker=Path(__file__).with_name('project_test_worker.py')
    return {'executable':str(Path(getattr(sys, '_base_executable', sys.executable)).resolve()),'arguments':['-I','-S','-B',str(worker.resolve())],
        'worker_sha256':hashlib.sha256(worker.read_bytes()).hexdigest(), 'timeout':5,
        'environment_keys':['SystemRoot','WINDIR','TEMP','TMP'], 'mode':'trusted-offline-fixture',
        'strong_filesystem_network_isolation':False}


def configuration(value, paths):
    if type(value) is not dict or value.get('name') not in ('json-contract','python-syntax'):
        raise ValueError('Only json-contract and python-syntax trusted fixtures are available.')
    if value['name']=='json-contract':
        if set(value)!={'name','expected'} or type(value['expected']) is not dict or set(value['expected'])!=set(paths):
            raise ValueError('Provide exact expected JSON for every transaction file.')
    elif set(value)!={'name'} or any(not p.endswith('.py') for p in paths):
        raise ValueError('Python syntax checks accept only inspected .py files.')
    from iris.memory.redaction import contains_secret
    if len(wire(value))>40000 or contains_secret(value):raise ValueError('Invalid bounded check configuration.')
    return value


def expected_checks(texts,config):
    rows=[]
    for path in sorted(texts):
        text=texts[path]
        suite={'name':'python-syntax'} if config['name']=='python-syntax' else {'name':'json-equals','expected':config['expected'][path]}
        rows.append({'path':path,'passed':checks(text,suite)['passed']})
    return {'checks':rows,'passed':all(row['passed'] for row in rows)}


def run_test(parent,payload):
    request=json.loads(payload);identity=identifier(request['transaction']);run=identifier(request['run'])
    root=Path(parent)/identity;plan=validate_plan(load_json(root,'manifest.json'))
    if digest(plan)!=request['manifest_digest'] or worker_identity()!=request['runner']:
        raise ValueError('Transaction or trusted runner changed after preview.')
    project=root/'project'
    if request['cwd']!=str(project) or plan['destination']!=str(project):raise ValueError('Test working directory changed.')
    rows=observe_files(project,plan)
    if rows!=request['revision']:raise ValueError('Test approval is stale; project changed.')
    config=configuration(request['configuration'],[r['path'] for r in rows])
    texts={r['path']:snapshot(project,r['path'])['text'] for r in rows}
    # Recheck every identity after collecting all input snapshots.
    if observe_files(project,plan)!=rows:raise ValueError('Project changed during input collection.')
    with locked_directory(root):
        (root/'runs').mkdir(exist_ok=True)
        with locked_directory(root/'runs'):(root/'runs'/run).mkdir()
    artifacts=root/'runs'/run
    write_new(artifacts,'request.json',payload.encode())
    env={key:os.environ[key] for key in ('SystemRoot','WINDIR') if key in os.environ}
    env.update(TEMP=str(artifacts),TMP=str(artifacts))
    runner=request['runner'];argv=[runner['executable'],*runner['arguments']]
    outcome=run_limited(argv,str(project),env,wire({'texts':texts,'configuration':config}).encode())
    write_new(artifacts,'stdout.txt',outcome['stdout'].encode())
    write_new(artifacts,'stderr.txt',outcome['stderr'].encode())
    state='failed'
    expected=expected_checks(texts,config)
    try:
        returned=json.loads(outcome['stdout'])
        if outcome['state']=='exited' and outcome['exit_code']==0 and returned==expected and expected['passed']:
            state='passed'
    except ValueError:pass
    if outcome['state'] in ('timeout','cancelled','output_limit'):state=outcome['state']
    try:
        if observe_files(project,plan)!=rows:state='stale'
    except (ValueError,OSError):state='stale'
    value={'transaction':identity,'run':run,'revision':rows,'state':state,'process':outcome,
        'runner':runner,'cwd':str(project),'checks':expected,'simulated':False,'arbitrary_project_code_executed':False}
    write_new(artifacts,'result.json',wire(value).encode())
    return value


def verify_test(parent,arguments,value):
    request=json.loads(arguments['payload']);root=Path(parent)/identifier(request['transaction'])
    plan=validate_plan(load_json(root,'manifest.json'))
    if digest(plan)!=request['manifest_digest'] or worker_identity()!=request['runner']:
        return False
    if request['cwd']!=str(root/'project') or plan['destination']!=request['cwd']:return False
    rows=observe_files(root/'project',plan)
    if rows!=request['revision'] or value.get('revision')!=rows:return False
    texts={row['path']:snapshot(root/'project',row['path'])['text'] for row in rows}
    config=configuration(request['configuration'],list(texts))
    expected=expected_checks(texts,config)
    if (value.get('checks')!=expected or value.get('transaction')!=request['transaction'] or value.get('run')!=request['run']
            or value.get('runner')!=request['runner'] or value.get('cwd')!=str(root/'project')
            or value.get('simulated') is not False or value.get('arbitrary_project_code_executed') is not False):return False
    artifacts=root/'runs'/identifier(request['run'])
    if load_json(artifacts,'result.json')!=value:return False
    process=value.get('process',{})
    for stream in ('stdout','stderr'):
        if metadata(artifacts,(stream+'.txt',),32768).decode('utf8')!=process.get(stream):return False
    if value.get('state')=='passed':
        return process.get('state')=='exited' and type(process.get('exit_code')) is int and process['exit_code']==0 and expected['passed'] is True and json.loads(process.get('stdout',''))==expected
    return value.get('state') in ('failed','timeout','cancelled','output_limit') and not (process.get('exit_code')==0 and expected['passed'] and process.get('state')=='exited')

