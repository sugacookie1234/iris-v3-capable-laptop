"""Optional bounded offline status adapter. No provider, memory or tool authority.

Only reviewed vendored Python is executed. Audit tripwires are not an OS sandbox
for arbitrary third-party plugins/native code; adding those is unsupported.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

def project_brief(report, *, selected=False, timeout=3, cancelled=lambda:False):
    if not selected:return {'status':'disabled','text':'OpenJarvis was not selected.'}
    if type(timeout) not in (int,float) or not 0<timeout<=10:raise ValueError('Timeout must be bounded.')
    worker=Path(__file__).with_name('openjarvis_worker.py')
    if not worker.is_file() or not (worker.parent/'vendor/openjarvis/manifest.json').is_file():
        return {'status':'unavailable','text':'Optional OpenJarvis component is unavailable. The host report remains usable.'}
    # Export counts and host-authored generic steps only; never document text, paths or private memory.
    request={'project':'Selected project','documents':len(report['sources']),'findings':len(report['findings']),
             'next_steps':['Review reported findings against current source.','Review tracked changes.','Run separately approved checks.']}
    payload=json.dumps(request).encode()
    if cancelled():return {'status':'cancelled','text':'OpenJarvis cancelled.'}
    try:
        with tempfile.TemporaryDirectory(prefix='iris-openjarvis-') as folder, tempfile.TemporaryFile() as output:
            env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}
            env.update(HOME=folder,USERPROFILE=folder,TEMP=folder,TMP=folder,OPENJARVIS_HOME=folder)
            process=subprocess.Popen([sys.executable,'-I','-S','-B',str(worker)],stdin=subprocess.PIPE,stdout=output,
                stderr=subprocess.DEVNULL,cwd=folder,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            start=time.monotonic()
            try:
                process.stdin.write(payload+b'\n');process.stdin.close()
                while process.poll() is None:
                    if cancelled():return {'status':'cancelled','text':'OpenJarvis cancelled.'}
                    if time.monotonic()-start>=timeout:return {'status':'timeout','text':'OpenJarvis timed out; the host report remains usable.'}
                    if output.tell()>8192:return {'status':'failed','text':'Component response exceeded the bound.'}
                    time.sleep(.01)
                output.seek(0);raw=output.read(8193)
                if process.returncode or len(raw)>8192:raise ValueError('Component failed')
                value=json.loads(raw)
                if (type(value) is not dict or set(value)!={'status','text','executed','upstream','revision'} or value['status']!='ok'
                    or value['executed'] is not False or type(value['text']) is not str or len(value['text'])>4000
                    or value['upstream']!='SimpleAgent' or value['revision']!='b70395464f69dab93b7c901bf2bf1745f529906a'):
                    raise ValueError('Unsupported component result')
                return value
            finally:
                if process.poll() is None:process.kill()
                process.wait()
    except (OSError,ValueError,subprocess.SubprocessError):
        return {'status':'failed','text':'OpenJarvis failed validation; the host report remains usable.'}
