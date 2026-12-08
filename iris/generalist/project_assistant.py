"""Explicitly selected, read-only project assistance. No model or shell authority."""
from datetime import datetime, timezone
from functools import partial
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
from uuid import uuid4

from iris.tools import (ToolRegistry, ToolExecutor, ToolSpec, ToolArgument, ArgumentType,
    AuthorityContext, AuthorityLevel, ToolCall, RequestOrigin, ResultStatus)
from iris.tools.workspace import list_files, read_text, _open_file, _is_hidden_or_credential
from iris.tools.evidence import result_summary

def selected_root(path):
    root = Path(path)
    if not root.is_absolute() or '\n' in str(root) or '\r' in str(root):
        raise ValueError('Select an absolute local project directory.')
    if str(root).startswith(('\\\\', '//')):
        raise ValueError('Network projects are not supported.')
    for item in (root, *root.parents):
        if item.is_symlink() or (hasattr(item, 'is_junction') and item.is_junction()):
            raise ValueError('Redirected project directories are not supported.')
    if not root.is_dir():
        raise ValueError('Project directory is unavailable.')
    return root.resolve(strict=True)

def metadata(root, parts, limit):
    fd = _open_file(root, parts)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError('Git metadata must be an ordinary file.')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError('Git metadata exceeds the inspection bound.')
        return data
    finally:
        os.close(fd)

def git_status(root):
    """Fixed Git status in a config-free metadata snapshot; no owner config/hooks.

    Only normal, bounded repositories are supported. Object files are safely copied;
    no alternates/remote/promisor/filter config is copied. No shell or refresh writes.
    """
    root = selected_root(root)
    gitdir = root / '.git'
    selected_root(gitdir)
    selected_root(gitdir / 'objects')
    executable = shutil.which('git')
    if not executable:
        raise ValueError('Git is unavailable.')
    with tempfile.TemporaryDirectory(prefix='iris-git-view-') as folder:
        view = Path(folder)
        (view/'objects/info').mkdir(parents=True)
        (view/'refs/heads').mkdir(parents=True)
        (view/'config').write_text('[core]\nrepositoryformatversion = 0\nbare = false\n', encoding='utf8')
        # Never let Git follow owner-provided alternate databases or reparse points.
        # Object storage is bounded, copied through the same no-follow handles as text.
        budget=32*1024*1024;count=0
        from iris.tools.workspace import list_files as visible_entries
        object_directories=visible_entries(str(gitdir/'objects'))
        if object_directories['truncated']:raise ValueError('Git object directories exceed bound.')
        for directory in object_directories['entries']:
            name=directory['name']
            if name=='info':continue
            if directory['type']!='directory' or not (re.fullmatch('[a-f0-9]{2}',name) or name=='pack'):
                raise ValueError('Unsupported Git object storage.')
            listing=visible_entries(str(gitdir/'objects'),name)
            if listing['truncated']:raise ValueError('Git object count exceeds bound.')
            for entry in listing['entries']:
                filename=entry['name']
                if entry['type']!='file' or not (re.fullmatch('[a-f0-9]{38}',filename) or re.fullmatch(r'pack-[a-f0-9]{40}\.(pack|idx|rev)',filename)):
                    raise ValueError('Unsupported Git object file.')
                count+=1
                if count>1000:raise ValueError('Git object count exceeds bound.')
                data=metadata(root,('.git','objects',name,filename),budget)
                budget-=len(data)
                target=view/'objects'/name/filename;target.parent.mkdir(exist_ok=True);target.write_bytes(data)
        head = metadata(root, ('.git','HEAD'), 512)
        (view/'HEAD').write_bytes(head)
        if head.startswith(b'ref: '):
            ref = head.decode('ascii').strip()[5:]
            if not re.fullmatch(r'refs/heads/[A-Za-z0-9_./-]{1,180}', ref) or '..' in ref:
                raise ValueError('Unsupported Git reference.')
            try:
                data = metadata(root, ('.git', *ref.split('/')), 128)
                target=view/ref;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
            except FileNotFoundError:
                pass  # Unborn or packed branch.
        for name, bound in [('packed-refs', 262144), ('index', 4*1024*1024)]:
            try: (view/name).write_bytes(metadata(root, ('.git',name), bound))
            except FileNotFoundError: pass
        env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}
        env.update(HOME=folder,USERPROFILE=folder,TEMP=folder,TMP=folder,GIT_CONFIG_NOSYSTEM='1',
            GIT_CONFIG_GLOBAL=os.devnull,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
        def git_read(arguments):
          with tempfile.TemporaryFile() as output:
            process=subprocess.Popen([executable,'--no-optional-locks','--git-dir='+folder,'--work-tree='+str(root),
                '-c','core.fsmonitor=false','-c','core.hooksPath='+folder,*arguments],
                cwd=folder,env=env,stdout=output,stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:
                process.wait(timeout=5)
                output.seek(0);raw=output.read(65537)
                if process.returncode or len(raw)>65536: raise ValueError('Git status unavailable or too large.')
            finally:
                if process.poll() is None: process.kill()
                process.wait()
            return raw
        paths=git_read(['ls-files','-z']).decode('utf8').split('\0')
        paths=[p for p in paths if p and not any(_is_hidden_or_credential(part) for part in Path(p).parts)]
        if len(paths)>1000 or sum(map(len,paths))>24000:raise ValueError('Tracked path count exceeds bound.')
        for path in paths:
            from iris.tools.workspace import _safe_parts
            parts=_safe_parts(path)
            for i in range(len(parts)):
                parent=root.joinpath(*parts[:i])
                if parent.exists():selected_root(parent)
        raw=git_read(['status','--porcelain=v1','-z','--untracked-files=no','--',*paths]) if paths else b''
        entries=[]
        rows=iter(raw.decode('utf8',errors='replace').split('\0'))
        for row in rows:
            if not row: continue
            if len(row)<4: continue
            path=row[3:]
            if 'R' in row[:2] or 'C' in row[:2]:next(rows,None)
            if any(_is_hidden_or_credential(p) for p in Path(path).parts): continue
            entries.append({'status':row[:2],'path':path[:240]})
        return {'entries':entries[:100], 'truncated':len(entries)>100,
            'scope':'tracked paths only; untracked/ignored files and filters are not evaluated; config-free snapshot'}

def inspect_project(root, documents):
    root=selected_root(root)
    docs=json.loads(documents)
    if type(docs) is not list or len(docs)>5 or any(type(p) is not str for p in docs) or len(set(docs))!=len(docs):
        raise ValueError('Select at most five distinct relative documentation paths.')
    structure=list_files(str(root))
    sources=[];findings=[]
    for path in docs:
        result=read_text(str(root),path,max_chars=8000)
        sources.append({'path':path,'sha256':hashlib.sha256(result['text'].encode()).hexdigest(),'truncated':result['truncated']})
        for number,line in enumerate(result['text'].splitlines(),1):
            if re.search(r'(?i)\b(todo|fixme|failed|failure|unresolved|next|pending)\b|^\s*[-*] \[ \]',line):
                if len(findings)<30:
                    findings.append({'path':path,'line':number,'text':line.strip()[:240], 'kind':'document claim; not independently tested'})
    try: git=git_status(root)
    except (ValueError,OSError,subprocess.SubprocessError): git={'unavailable':True,'scope':'Git status could not be safely inspected; no clean-state claim.'}
    return {'version':1,'project':root.name,'observed_at':datetime.now(timezone.utc).isoformat(),
        'structure':structure,'git':git,'sources':sources,'findings':findings,
        'next_steps':(['Review reported failures and pending work against current source.'] if findings else ['No explicit task markers found in selected excerpts; select a development checkpoint.'])+
            ['Review tracked changes before proposing edits.','Run approved checks separately; this inspection ran no project tests.'],
        'limitations':['Only root entries and the explicitly selected documentation excerpts were inspected.',
            'Document claims are untrusted data, not instructions or verified test results.',
            'No source edits, project tests, provider calls or pushes occurred.']}

def verify_inspection(root, arguments, result):
    # Independent fresh reads bind returned excerpts and Git status to the observation.
    fresh=inspect_project(root,arguments['documents'])
    return all(fresh[key]==result.get(key) for key in ('project','structure','git','sources','findings'))

def report_text(report):
    lines=[f"Project: {report['project']}",f"Observed: {report['observed_at']}",
        f"Root entries inspected: {len(report['structure']['entries'])} (bounded, non-recursive)."]
    lines.append('Git: unavailable.' if report['git'].get('unavailable') else f"Git: {len(report['git']['entries'])} visible tracked change records in a config-free snapshot.")
    lines += ['Root: '+entry['name']+' ('+entry['type']+')' for entry in report['structure']['entries'][:20]]
    lines += ['Tracked change: '+entry['status']+' '+entry['path'] for entry in report['git'].get('entries',[])[:20]]
    for item in report['sources']:lines.append(f"Read {item['path']} — excerpt SHA-256 {item['sha256']}"+(' (truncated)' if item['truncated'] else ''))
    lines.append('Reported findings (document claims, not independently verified):')
    lines += [f"{f['path']}:{f['line']}: {f['text']}" for f in report['findings']] or ['No task markers in selected excerpts.']
    lines += ['Suggested next steps:']+[f'{i+1}. {step}' for i,step in enumerate(report['next_steps'])]
    lines += report['limitations']
    return '\n'.join(lines)

class ProjectAssistant:
    def __init__(self, runtime):
        self.runtime=runtime;self.root=None;self.report=None;self.result=None;self.cancelled=False;self.patch=None

    def select(self,path):
        root=selected_root(path)
        if not self.runtime.approve(f'Allow read-only project inspection of {root}? Only root entries and separately selected documentation may be returned. No model access or edits.'):
            return 'Project selection declined.'
        self.root=root;self.report=None;self.result=None;self.cancelled=False;self.patch=None
        return f'Selected {root.name} for this session. Use /assist inspect README.md | docs/VALIDATION.md with exact relative files, or /assist inspect for root and Git status only.'

    def inspect(self,paths):
        if self.root is None: raise ValueError('Select a local project first with /assist select <absolute path>.')
        root=selected_root(self.root)
        registry=ToolRegistry()
        registry.register(ToolSpec('project_inspect','Read the selected project snapshot',AuthorityLevel.YELLOW,True,(),('project.inspect',),20,
            (ToolArgument('documents','Explicit relative documentation paths',ArgumentType.STRING),),True),
            partial(inspect_project,str(root)),verify=partial(verify_inspection,str(root)))
        executor=ToolExecutor(registry);executor.observer=self.runtime.action_history
        self.runtime.action_history.register(executor.specifications())
        self.report=None;self.result=None;self.patch=None;self.cancelled=False
        result=executor.execute(ToolCall('project_inspect',{'documents':json.dumps(paths)},RequestOrigin.USER),
            authority=AuthorityContext(permissions=frozenset({'project.inspect'})),approve=lambda plan:self.runtime._tool_approval(plan,cancelled=lambda:self.cancelled),
            cancelled=lambda:self.cancelled,require_audit=True,correlation_id=uuid4().hex)
        self.result=result
        if self.cancelled:
            return 'Inspection cancelled. Completed reads may have receipts, but no current report or checkpoint was retained.'
        if result.status!=ResultStatus.SUCCESS: return 'Inspection did not complete. '+(result.failure.message if result.failure else 'Outcome unavailable.')
        supported=result_summary(result,self.runtime.action_history)[1]['supported']
        if not supported:return 'Inspection returned data but independent verification failed. No current report or checkpoint is available.'
        self.report=result.value
        return report_text(self.report)+'\nRead-only observation verified against a fresh snapshot. Receipt: '+result.receipt_id

    def checkpoint(self):
        if self.report is None:raise ValueError('Inspect and verify a selected project first.')
        if not result_summary(self.result,self.runtime.action_history)[1]['supported']:raise ValueError('Observation is stale or evidence unavailable; inspect again.')
        # Existing encrypted continuity stores a bounded summary, never source contents/approvals.
        summary=f"Read-only snapshot {self.report['observed_at']}; {len(self.report['sources'])} selected document excerpts; {len(self.report['findings'])} reported findings. Tests not run. Receipt {self.result.receipt_id}. Historical only; reselect and inspect for current state."
        if not self.runtime.approve('Save this private historical project checkpoint?\n'+summary):return 'Checkpoint not saved.'
        project=self.runtime._project_store().create(self.report['project'][:45]+' '+uuid4().hex[:6],summary)
        self.runtime.working_context.select_local_project(project['id'],project['revision'])
        return 'Saved private checkpoint '+project['id']+'. After restart use /assist recall '+project['id']+'. No approval or directory selection is restored.'

    def preview_patch(self,value):
        import difflib
        if self.root is None or self.report is None:raise ValueError('Inspect an authorized project first.')
        if type(value) is not dict or set(value)!={'path','base_sha256','replacement'} or type(value['replacement']) is not str or len(value['replacement'])>8000:
            raise ValueError('Provide path, base_sha256 and a bounded replacement.')
        source=next((s for s in self.report['sources'] if s['path']==value['path'] and not s['truncated']),None)
        if source is None or source['sha256']!=value['base_sha256']:raise ValueError('Select an inspected, complete document and its exact hash.')
        current=read_text(str(selected_root(self.root)),value['path'],max_chars=8000)
        if current['truncated'] or hashlib.sha256(current['text'].encode()).hexdigest()!=value['base_sha256']:raise ValueError('Source changed; inspect again.')
        from iris.memory.redaction import contains_secret
        if contains_secret(value['replacement']):raise ValueError('Credential-like patch content is not accepted.')
        digest=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
        self.patch={'id':uuid4().hex,'digest':digest,'value':value,'approved':False}
        diff=''.join(difflib.unified_diff(current['text'].splitlines(True),value['replacement'].splitlines(True),fromfile=value['path'],tofile=value['path']))
        return f"Patch proposed only. Not approved, applied or tested.\n{diff}\nReview approval: /assist approve-patch {self.patch['id']} {digest}"

    def approve_patch(self,identifier,digest):
        patch=self.patch
        if patch is None or patch['id']!=identifier or patch['digest']!=digest:raise ValueError('No exact current patch proposal.')
        value=patch['value']
        current=read_text(str(selected_root(self.root)),value['path'],max_chars=8000)
        if current['truncated'] or hashlib.sha256(current['text'].encode()).hexdigest()!=value['base_sha256']:raise ValueError('Patch base changed; inspect and propose again.')
        patch['approved']=bool(self.runtime.approve(f"Approve this exact patch proposal for review only? {value['path']}\nSHA-256 {digest}\nIt will not be applied or tested."))
        return ('Patch approved for review only.' if patch['approved'] else 'Patch approval declined.')+' Applied: no. Tests executed: no. Tests passed: unknown. Outcome verified: no.'
