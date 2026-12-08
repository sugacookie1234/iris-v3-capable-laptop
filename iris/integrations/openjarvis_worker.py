"""Offline pinned SimpleAgent component; never imports provider/tool plugins."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import types

SOURCE=Path(__file__).parent/'vendor/openjarvis'

def run():
    request=json.loads(sys.stdin.readline(65537))
    manifest=json.loads((SOURCE/'manifest.json').read_text())
    names=['core.types','core.registry','core.events','core.paths','core.config','engine._stubs','agents._stubs','agents.simple']
    for name in names:
        data=(SOURCE/(name.replace('.','/')+'.py')).read_bytes()
        if hashlib.sha256(data).hexdigest()!=manifest['files'][name]:raise ValueError('Component changed')
    stdlib=Path(os.__file__).resolve().parent
    def guard(event,args):
        if event.startswith(('socket.','subprocess.','os.system','os.spawn','ctypes.dlopen')):raise PermissionError('Offline only')
        if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
            path=Path(os.fsdecode(args[0])).resolve()
            mode,flags=args[1:3]
            if (isinstance(mode,str) and any(c in mode for c in 'wax+')) or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):raise PermissionError('Read only')
            if not(path.is_relative_to(SOURCE.resolve()) or path.is_relative_to(stdlib)):raise PermissionError('Outside component')
    sys.addaudithook(guard)
    for name in ('openjarvis','openjarvis.core','openjarvis.engine','openjarvis.agents'):
        module=types.ModuleType(name);module.__path__=[];sys.modules[name]=module
    for name in names:
        full='openjarvis.'+name
        spec=importlib.util.spec_from_file_location(full,SOURCE/(name.replace('.','/')+'.py'))
        module=importlib.util.module_from_spec(spec);sys.modules[full]=module;spec.loader.exec_module(module)
    from openjarvis.agents.simple import SimpleAgent
    from openjarvis.agents._stubs import AgentContext
    from openjarvis.core.types import Message,Role,Conversation
    class OfflineStatusEngine:
        def generate(self,messages,**kwargs):
            # Real injected engine interface, deterministic formatting; no model intelligence claim.
            value=json.loads(messages[-1].content)
            lines=[f"OpenJarvis offline project brief: {value['project']}",
                f"Selected document excerpts: {value['documents']}. Reported findings: {value['findings']}.",
                'Suggested order (deterministic):']
            lines += [f'{i+1}. {text}' for i,text in enumerate(value['next_steps'])]
            lines.append('No model inference or tools executed by OpenJarvis. Use the host report for evidence.')
            return {'content':'\n'.join(lines)}
    context=AgentContext(conversation=Conversation(messages=[Message(role=Role.SYSTEM,content='IRIS owns identity, permissions and memory. Format status only.')]))
    result=SimpleAgent(OfflineStatusEngine(),'offline-status',temperature=0,max_tokens=512).run(json.dumps(request),context)
    print(json.dumps({'status':'ok','text':result.content,'executed':False,'upstream':'SimpleAgent','revision':manifest['revision']}))

if __name__=='__main__':
    try:run()
    except Exception:
        print(json.dumps({'status':'failed','text':'The pinned component could not produce a validated offline result.'}));sys.exit(1)
