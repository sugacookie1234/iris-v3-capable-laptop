"""Reviewed Windows UIA/Shell broker; no model commands or foreground input."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import re
import subprocess
import time

from iris.desktop.windows_controls import _windows_directory
from iris.integrations import screen
from iris.tools.limited_process import LimitedHelper,run_limited
from iris.security.guard import child_environment


class UnsupportedTarget(RuntimeError):
    pass


class WindowsAutomation:
    mode = 'real'
    def __init__(self):self.sharing=False;self.helper=None;self.asked=0

    @contextmanager
    def action(self):
        """One PowerShell for every look of a single approved action; starting one for each took 2 to 3 s a time.

        Nothing is carried over but the loaded libraries and the list of allowed programs: every request finds its
        window and checks its identity afresh, under the same limits.
        """
        self.sharing=True
        try:yield self
        finally:self.sharing=False;self.release()

    def release(self):
        helper,self.helper=self.helper,None
        if helper is not None:helper.close()

    def _ask(self,argv,cwd,env,request):
        if self.helper is None:self.helper=LimitedHelper(argv,cwd,env,output_limit=32768)
        self.asked+=1
        result=self.helper.ask(json.dumps({**request,'id':self.asked},ensure_ascii=True).encode(),timeout=5)
        try:value=json.loads(result['stdout']) if result['state']=='answered' else None
        except ValueError:value=None
        if type(value) is not dict or value.pop('id',None)!=self.asked:
            self.release()  # the request may have taken effect: only one that just looks may be asked again, by a new helper
            return None
        return value

    def call(self, operation, **data):
        if os.name != 'nt':
            raise UnsupportedTarget('Windows required.')
        script = Path(__file__).with_name('uia_bridge.ps1')
        powershell = _windows_directory() / 'System32/WindowsPowerShell/v1.0/powershell.exe'
        env = {k:os.environ[k] for k in ('SystemRoot','WINDIR','TEMP','TMP','USERPROFILE','LOCALAPPDATA','ProgramFiles') if k in os.environ}
        argv = [str(powershell),'-NoLogo','-NoProfile','-NonInteractive','-File',str(script)]
        request = {'operation':operation,**data}
        unavailable = 'Accessibility broker unavailable, timed out, or target changed; no fallback input.'
        if self.sharing:
            value = self._ask(argv,str(script.parent),env,request)
            if value is None and operation in ('discover','document','explorer'):
                value = self._ask(argv,str(script.parent),env,request)  # these only look, so once more is safe
            if value is None:
                raise UnsupportedTarget(unavailable)
        else:
            result = run_limited(argv,str(script.parent),env,json.dumps(request,ensure_ascii=True).encode(),
                timeout=5,output_limit=32768)
            if result['state'] != 'exited' or result['exit_code'] != 0:
                raise UnsupportedTarget(unavailable)
            value = json.loads(result['stdout'].lstrip('\ufeff'))
        if type(value) is not dict:
            raise UnsupportedTarget('Invalid accessibility observation.')
        if 'error' in value:
            raise UnsupportedTarget(' '.join(str(value['error']).split())[:160])
        return value

    def launch(self, app, path=None):
        windows = _windows_directory()
        commands = {'notepad':[str(windows/'System32/notepad.exe'),str(path)],
            'calculator':[str(windows/'System32/calc.exe')],
            'explorer':[str(windows/'explorer.exe'),'/n,',str(path)]}
        if app not in commands or (app != 'calculator' and not isinstance(path,Path)):
            raise ValueError('Unknown launch target.')
        problem=screen.ready()
        if problem:raise UnsupportedTarget(problem)
        subprocess.Popen(commands[app],shell=False,close_fds=True,env=child_environment())

    waiting = 8  # seconds a new window or folder may take to show; each look takes 0.1 to 3 s

    def _looks(self, least):
        """Look again until the time is up, and at least this often: quick looks must not mean a shorter wait."""
        end=time.monotonic()+self.waiting;seen=0
        while seen<least or time.monotonic()<end:
            yield
            seen+=1;time.sleep(.2)

    def _notepad_windows(self, path):
        matches=[]
        for row in self.call('discover',app='notepad')['windows']:
            if path.stem not in row['name']:  # the title may hide the extension; 'document' settles the exact file
                continue
            try: self.call('document',identity=row['identity'],filename=path.name)
            except UnsupportedTarget: continue
            matches.append(row['identity'])
        return matches

    def open_notepad(self, path):
        # Path's random workspace prefix must be in the filename, not just the directory.
        matches=self._notepad_windows(path)  # a window left open by an earlier approved edit of the same document
        if not matches:
            self.launch('notepad',path)
            for _ in self._looks(4):
                matches=self._notepad_windows(path)
                if matches:break
        if len(matches)!=1:
            raise UnsupportedTarget('No uniquely identified approved Notepad document.')
        return matches[0]

    def document(self, identity, path):
        return self.call('document',identity=identity,filename=path.name)

    def replace(self, identity, path, before, find, replacement):
        selected = self.call('select',identity=identity,filename=path.name,before=before,find=find)
        expected = find or before
        if selected['selected'] != expected:
            raise UnsupportedTarget('Selection did not match approved text.')
        fresh = self.document(identity,path)
        if fresh['text'] != before or any(fresh[k] != selected[k] for k in ('edit_hwnd','class','pid')):
            raise UnsupportedTarget('Editor changed after selection.')
        # UIA resolves and selects the real editor. Only then permit a fixed Rich Edit
        # replacement message to that native child; never SendInput/SendKeys/clipboard.
        hwnd = fresh['edit_hwnd']
        if (type(hwnd) is not int or hwnd<=0 or fresh['pid']!=identity['pid']
                or fresh['class'] not in ('RichEditD2DPT','RICHEDIT50W','RichEdit20W','Edit')):
            raise UnsupportedTarget('This editor has no supported, exact native text boundary.')
        user=ctypes.WinDLL('user32',use_last_error=True)
        user.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
        user.IsChild.argtypes=[wintypes.HWND,wintypes.HWND]
        user.IsChild.restype=wintypes.BOOL
        user.GetClassNameW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
        pid=wintypes.DWORD();name=ctypes.create_unicode_buffer(256)
        user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
        user.GetClassNameW(hwnd,name,len(name))
        if pid.value!=identity['pid'] or name.value!=fresh['class'] or not user.IsChild(identity['hwnd'],hwnd):
            raise UnsupportedTarget('Native editor identity is stale.')
        user.SendMessageTimeoutW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM,
            wintypes.UINT,wintypes.UINT,ctypes.POINTER(ctypes.c_size_t)]
        user.SendMessageTimeoutW.restype=wintypes.LPARAM
        # EM_GETSEL result packs UTF-16 offsets for our <=2000 character documents.
        positions=ctypes.c_size_t()
        if not user.SendMessageTimeoutW(hwnd,0x00B0,0,0,2,500,ctypes.byref(positions)):
            raise UnsupportedTarget('Selection cannot be verified.')
        start=positions.value & 0xffff;end=(positions.value>>16)&0xffff
        buffer=ctypes.create_unicode_buffer(4096);count=ctypes.c_size_t()
        if not user.SendMessageTimeoutW(hwnd,0x000D,len(buffer),ctypes.addressof(buffer),2,500,ctypes.byref(count)):
            raise UnsupportedTarget('Native text cannot be read.')
        normal=lambda text:text.replace('\r\n','\n').replace('\r','\n')
        native=buffer.value.encode('utf-16-le')
        if normal(buffer.value)!=before or normal(native[start*2:end*2].decode('utf-16-le')) != expected:
            raise UnsupportedTarget('Native selection differs from UIA selection.')
        text=ctypes.create_unicode_buffer(replacement.replace('\n','\r\n'))
        value=ctypes.c_size_t()
        if not user.SendMessageTimeoutW(hwnd,0x00C2,1,ctypes.addressof(text),2,500,ctypes.byref(value)):
            raise UnsupportedTarget('Replacement outcome unknown.')

    def save(self, identity, path, after):
        self.call('save',identity=identity,filename=path.name,after=after)

    def open_calculator(self):
        # A Calculator that was already running may be the owner's. It is excluded by process and window, never
        # cleared; only a process and window that appear after this launch can be used.
        before=self.call('discover',app='calculator')
        processes=set(before.get('running') or ())|{row['identity']['pid'] for row in before['windows']}
        windows={row['identity']['hwnd'] for row in before['windows']}
        self.launch('calculator')
        for _ in self._looks(6):  # the tool's own limit still applies
            rows=[row['identity'] for row in self.call('discover',app='calculator')['windows']
                  if row['identity']['pid'] not in processes and row['identity']['hwnd'] not in windows]
            if len(rows)==1:return rows[0]
            if len(rows)>1:break
        raise UnsupportedTarget('No single new Calculator window appeared. A Calculator that was already open was not used.'
                                if processes else 'No unique new Calculator window.')

    def calculate(self, identity, left, operator, right):
        return self.call('calculate',identity=identity,left=left,operator=operator,right=right)

    def explorer(self, path, previous=None):
        rows=self.call('explorer')['windows']
        if previous is None:
            old={row['identity']['hwnd'] for row in rows}
            self.launch('explorer',path)
        else:
            old=set()
            self.call('navigate',identity=previous['identity'],before=previous['path'],path=str(path))
        for _ in self._looks(3):
            rows=self.call('explorer')['windows']
            matches=[r for r in rows if os.path.normcase(r['path'])==os.path.normcase(str(path))
                and r['identity']['hwnd'] not in old and (previous is None or r['identity']==previous['identity'])]
            if len(matches)==1:return matches[0]
            if len(matches)>1:break
        raise UnsupportedTarget('Explorer location not independently verified.')


class SimulatedAutomation:
    """Offline fixture implementation; never eligible for real completion receipts."""
    mode='simulation'
    def __init__(self):self.text='';self.identity={'pid':1,'hwnd':2,'exe':'simulation','started':'1'}
    def open_notepad(self,path):self.text=path.read_text(encoding='utf-8-sig');return dict(self.identity)
    def document(self,identity,path):return {'text':self.text}
    def replace(self,identity,path,before,find,replacement):
        if self.text!=before:raise UnsupportedTarget('Stale simulation.')
        self.text=before.replace(find,replacement,1) if find else replacement
    def save(self,identity,path,after):path.write_text(self.text,encoding='utf-8')
    def open_calculator(self):return dict(self.identity)
    def calculate(self,identity,left,operator,right):
        from iris.integrations.windows_productivity import arithmetic
        return {'display':'Display is '+arithmetic(left+operator+right)['expected'],'invoked':['simulated']}
    def explorer(self,path,previous=None):return {'identity':dict(self.identity),'path':str(path)}
