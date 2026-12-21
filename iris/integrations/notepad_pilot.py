"""Opt-in scratch-note pilot. No keyboard, clipboard, shell or existing-window writes.

This is a trusted host adapter, not a sandbox for hostile local processes.
Only classic Notepad with a native Edit control can produce verified evidence.
"""
from dataclasses import dataclass, asdict
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

from iris.integrations.ufo_notepad import validated_text
from iris.tools import (ToolRegistry, ToolExecutor, ToolSpec, ToolArgument, ArgumentType,
    AuthorityContext, AuthorityLevel, ToolCall, RequestOrigin, ResultStatus)
from iris.tools.evidence import result_summary
from iris.security.guard import child_environment


def sha(data):
    return hashlib.sha256(data).hexdigest()


def executable():
    from iris.desktop.windows_controls import _windows_directory
    if os.name != 'nt':
        raise ValueError('The pilot requires Windows.')
    return _windows_directory() / 'System32' / 'notepad.exe'


def require_classic_host():
    # Windows 11's System32 launcher can reuse a packaged app's existing window.
    # Reject before creating files or launching; no attempt to discover/reuse it.
    if os.name != 'nt' or not 19041 <= sys.getwindowsversion().build <= 19045:
        raise ValueError('Pilot currently supports Windows 10 builds 19041–19045 only; packaged Notepad is not enabled.')


def scratch_path(target):
    if type(target) is not str or not re.fullmatch('[a-f0-9]{32}', target):
        raise ValueError('Invalid disposable target.')
    return Path(tempfile.gettempdir()) / ('iris-notepad-' + target) / 'scratch.txt'


@dataclass(frozen=True)
class ScratchPlan:
    target: str
    text: str
    executable: str
    executable_sha256: str
    path: str
    steps: tuple = ('create_new_text_file', 'launch_new_notepad', 'read_file_and_window')

    def validate(self):
        validated_text(self.text)
        if (self.path != str(scratch_path(self.target)) or self.executable != str(executable())
                or not re.fullmatch('[a-f0-9]{64}', self.executable_sha256)
                or self.steps != ('create_new_text_file', 'launch_new_notepad', 'read_file_and_window')):
            raise ValueError('Unregistered scratch-note plan.')

    def digest(self):
        self.validate()
        return sha(json.dumps(asdict(self), sort_keys=True).encode())


def prepare(text):
    validated_text(text)
    require_classic_host()
    target = uuid4().hex
    app = executable()
    return ScratchPlan(target, text, str(app), sha(app.read_bytes()), str(scratch_path(target)))


class NativeNotepad:
    """Reads only windows belonging to the child retained by Popen.

    Modern packaged Notepad may delegate to another PID: that is unsupported,
    never a reason to search existing windows or send input to the foreground.
    """
    def __init__(self):
        self.user = ctypes.WinDLL('user32', use_last_error=True)
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        u, k = self.user, self.kernel
        self.callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        u.EnumWindows.argtypes = [self.callback, wintypes.LPARAM]
        u.EnumWindows.restype = wintypes.BOOL
        u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        u.IsWindowVisible.argtypes = [wintypes.HWND]
        u.IsWindowVisible.restype = wintypes.BOOL
        u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
        u.FindWindowExW.restype = wintypes.HWND
        u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
            wintypes.LPARAM, wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
        u.SendMessageTimeoutW.restype = wintypes.LPARAM
        k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD,
            wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        k.QueryFullProcessImageNameW.restype = wintypes.BOOL

    def launch(self, plan):
        return subprocess.Popen([plan.executable, plan.path], shell=False, close_fds=True,
                                env=child_environment())

    def observe(self, process, plan):
        if process.poll() is not None:
            raise ValueError('Launched process exited or delegated; no attachment allowed.')
        image = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(image))
        if (not self.kernel.QueryFullProcessImageNameW(int(process._handle), 0, image, ctypes.byref(size))
                or os.path.normcase(image.value) != os.path.normcase(plan.executable)):
            raise ValueError('Launched executable identity changed.')
        matches = []
        @self.callback
        def visit(hwnd, _):
            pid = wintypes.DWORD()
            self.user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == process.pid and self.user.IsWindowVisible(hwnd):
                cls = ctypes.create_unicode_buffer(256)
                self.user.GetClassNameW(hwnd, cls, len(cls))
                if cls.value == 'Notepad':
                    matches.append(hwnd)
            return True
        self.user.EnumWindows(visit, 0)
        if len(matches) != 1:
            return None
        hwnd = matches[0]
        edit = self.user.FindWindowExW(hwnd, None, 'Edit', None)
        if not edit:
            return None
        pid = wintypes.DWORD()
        self.user.GetWindowThreadProcessId(edit, ctypes.byref(pid))
        if pid.value != process.pid:
            raise ValueError('Editor ownership mismatch.')
        # WM_GETTEXT is read-only; bounded buffer and timeout, never input injection.
        buffer = ctypes.create_unicode_buffer(4096)
        count = ctypes.c_size_t()
        if not self.user.SendMessageTimeoutW(edit, 0x000D, len(buffer), ctypes.addressof(buffer),
                                             0x0002, 250, ctypes.byref(count)):
            return None
        if process.poll() is not None:
            raise ValueError('Process exited during observation.')
        return {'pid': process.pid, 'hwnd': int(hwnd), 'edit_hwnd': int(edit),
                'text': buffer.value.replace('\r\n', '\n')}


def run_plan(plan, approved_digest, *, backend=None, cancelled=lambda: False):
    from iris.tools.windows_paths import locked_path
    require_classic_host()
    if approved_digest != plan.digest():
        raise ValueError('Exact approved plan required.')
    result = {'mode': 'real', 'simulated': False, 'desktop_executed': False,
        'desktop_observed': False, 'state': 'unverified', 'proposal_digest': approved_digest,
        'target': plan.target, 'path': plan.path, 'file_created': False, 'identity': None,
        'file_sha256': None, 'window_sha256': None}
    def stop():
        if cancelled():
            result['state'] = 'cancelled'
            return True
        return False
    if stop():
        return result
    adapter = backend or NativeNotepad()
    path = Path(plan.path)
    # Lock every existing ancestor against junction/rename substitution.
    with locked_path(Path(plan.executable)):
        if sha(Path(plan.executable).read_bytes()) != plan.executable_sha256:
            raise ValueError('Executable changed since preview.')
        with locked_path(path.parent.parent, directory=True):
            if stop():
                return result
            path.parent.mkdir(exist_ok=False)
            with locked_path(path.parent, directory=True):
                with path.open('xb') as output:
                    output.write(plan.text.encode('utf-8-sig'))
                result['file_created'] = True
                with locked_path(path):
                    if stop():
                        return result
                    process = adapter.launch(plan)
                    result['desktop_executed'] = True
                    deadline = time.monotonic() + 4
                    while time.monotonic() < deadline:
                        if stop():
                            return result
                        observation = adapter.observe(process, plan)
                        if observation is not None:
                            result['desktop_observed'] = True
                            result['identity'] = {k: observation[k] for k in ('pid', 'hwnd', 'edit_hwnd')}
                            result['file_sha256'] = sha(path.read_bytes())
                            result['window_sha256'] = sha(observation['text'].encode())
                            if (result['file_sha256'] == sha(plan.text.encode('utf-8-sig'))
                                    and observation['text'] == plan.text):
                                result['state'] = 'verified'
                            break
                        time.sleep(.1)
    return result


def execute_scratch(target, text, executable, executable_sha256, path, digest):
    plan = ScratchPlan(target, text, executable, executable_sha256, path)
    return run_plan(plan, digest)


def verify_scratch(arguments, value):
    plan = ScratchPlan(**{k: arguments[k] for k in ('target','text','executable','executable_sha256','path')})
    identity = value.get('identity') if type(value) is dict else None
    return (type(identity) is dict and set(identity) == {'pid','hwnd','edit_hwnd'}
        and all(type(v) is int and v > 0 for v in identity.values())
        and value == {'mode':'real', 'simulated':False, 'desktop_executed':True,
            'desktop_observed':True, 'state':'verified', 'proposal_digest':plan.digest(),
            'target':plan.target, 'path':plan.path, 'file_created':True, 'identity':identity,
            'file_sha256':sha(plan.text.encode('utf-8-sig')), 'window_sha256':sha(plan.text.encode())}
        and arguments['digest'] == plan.digest()
        and all(value[k] is v for k,v in (('simulated',False),('desktop_executed',True),
                                         ('desktop_observed',True),('file_created',True))))


class NotepadPilotSession:
    def __init__(self, runtime):
        self.runtime = runtime
        self.enabled = False
        self.proposal = None
        self.generation = 0

    def disable(self):
        self.generation += 1
        self.enabled = False
        self.proposal = None

    def command(self, command):
        parts = command.split(maxsplit=2)
        action = parts[1] if len(parts)>1 else 'status'
        value = parts[2] if len(parts)>2 else ''
        if action in ('disable','cancel'):
            self.disable()
            return 'Notepad pilot disabled. Completed files/windows may remain; no automatic cleanup or retry.'
        generation = self.generation
        stopped = lambda: self.generation != generation or self.runtime._closed
        if action == 'status':
            return ('Notepad pilot enabled for this session.' if self.enabled else 'Notepad pilot disabled by default.') + ' Hardware acceptance pending. /notepad enable, preview <JSON string>, approve <digest>, cancel.'
        if action == 'enable':
            if self.runtime.approve('Enable the real Notepad scratch-note pilot for this session? Each new file/window still needs its exact preview and separate approval. No keyboard or clipboard access. Hardware acceptance is pending.', cancelled=stopped) and not stopped():
                self.enabled = True
                self.proposal = None
                return 'Notepad pilot enabled. Nothing launched. Use /notepad preview <JSON string>.'
            return 'Notepad pilot enablement declined.'
        if not self.enabled or stopped():
            raise ValueError('Enable the pilot first.')
        if action == 'preview':
            self.proposal = None
            plan = prepare(json.loads(value))
            digest = plan.digest()
            self.proposal = plan
            return ('REAL ACTION PREVIEW — nothing executed\nSteps: ' + ', '.join(plan.steps)
                + '\nNew target: ' + plan.target + '\nExecutable: ' + plan.executable
                + '\nExecutable SHA-256: ' + plan.executable_sha256 + '\nNew file: ' + plan.path
                + '\nExact text (JSON): ' + json.dumps(plan.text)
                + '\nOnly the newly launched process may be observed. Existing windows are never attached.'
                + '\nThe scratch file/window remain for manual review, including after cancellation or failure.'
                + '\nApprove once: /notepad approve ' + digest)
        if action != 'approve':
            raise ValueError('Unknown pilot command.')
        plan = self.proposal
        if plan is None or value != plan.digest():
            raise ValueError('No matching current preview.')
        self.proposal = None  # single use, including denial/failure
        registry = ToolRegistry()
        names = ('target','text','executable','executable_sha256','path','digest')
        registry.register(ToolSpec('notepad_scratch_real',
            'REAL: create a new disposable text file, launch its Notepad process, read file and native editor text. No input injection. Files/windows may remain after cancellation; no automatic cleanup.',
            AuthorityLevel.YELLOW, False, ('Create one scratch file','Launch one Notepad process'),
            ('notepad.scratch',), 10, tuple(ToolArgument(k,k,ArgumentType.STRING) for k in names), False),
            execute_scratch, verify=verify_scratch)
        executor = ToolExecutor(registry)
        executor.observer = self.runtime.action_history
        self.runtime.action_history.register(executor.specifications())
        args = {k:getattr(plan,k) for k in names if k!='digest'}
        args['digest'] = value
        result = executor.execute(ToolCall('notepad_scratch_real',args,RequestOrigin.USER),
            authority=AuthorityContext(permissions=frozenset({'notepad.scratch'})),
            approve=lambda p:self.runtime._tool_approval(p,cancelled=stopped), cancelled=stopped,
            require_audit=True, correlation_id=uuid4().hex)
        if (not stopped() and result.status == ResultStatus.SUCCESS
                and result_summary(result,self.runtime.action_history)[1]['supported']):
            return ('Real Notepad file and native editor text verified at observation time. Receipt: '
                + result.receipt_id + '\nFile: ' + plan.path + '\nIdentity: ' + json.dumps(result.value['identity'])
                + '\nNo keystrokes sent. Close and delete this scratch note manually when finished.')
        return ('No verified live completion. Receipt: ' + str(result.receipt_id)
            + '\nA file/window may remain at ' + plan.path
            + '. Check manually before any new preview. Modern delegated Notepad is unsupported; there is no fallback attachment.')
