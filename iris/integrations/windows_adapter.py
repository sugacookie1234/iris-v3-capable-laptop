"""Typed Windows-action boundary. Only a disposable simulated editor is available."""
from dataclasses import dataclass
import hashlib
import json
import re
from time import monotonic
from typing import Protocol


@dataclass(frozen=True)
class EditorTarget:
    application: str
    window: str
    simulated: bool = True

    def validate(self):
        if (self.application != 'iris.disposable-editor' or self.simulated is not True
                or not re.fullmatch('[a-f0-9]{32}', self.window)):
            raise ValueError('Only exact disposable simulated targets are allowed.')


@dataclass(frozen=True)
class EditorProposal:
    target: EditorTarget
    text: str
    steps: tuple = ('open', 'replace_text', 'read_back')
    version: int = 1

    def fingerprint(self):
        self.target.validate()
        from iris.integrations.ufo_notepad import validated_text
        validated_text(self.text)
        if self.steps != ('open', 'replace_text', 'read_back') or type(self.version) is not int or self.version != 1:
            raise ValueError('Unregistered editor workflow.')
        return hashlib.sha256(json.dumps({'version': self.version, 'app': self.target.application,
            'window': self.target.window, 'simulated': True, 'text': self.text, 'steps': self.steps},sort_keys=True).encode()).hexdigest()


class EditorBackend(Protocol):
    def open(self, target: EditorTarget): ...
    def replace_text(self, target: EditorTarget, text: str): ...
    def read_back(self, target: EditorTarget) -> dict: ...


class SimulatedEditor:
    def __init__(self, component):
        self.component = component
        self.target = None
        self.observation = None

    def open(self, target):
        target.validate()
        if self.target is not None:
            raise ValueError('Editor instance is single-use.')
        self.target = target

    def replace_text(self, target, text):
        if target != self.target or self.observation is not None:
            raise ValueError('Unexpected window or repeated effect.')
        self.observation = self.component(text, target.window)

    def read_back(self, target):
        if target != self.target or self.observation is None:
            raise ValueError('No matching simulated observation.')
        return dict(self.observation)


def execute_editor(proposal, approved_digest, backend, *, cancelled=lambda: False, timeout=10):
    fingerprint = proposal.fingerprint()
    if approved_digest != fingerprint or type(timeout) not in (int,float) or not 0 < timeout <= 10:
        raise ValueError('Exact approval and bounded deadline required.')
    start = monotonic(); records = []
    result = {'mode':'simulation','desktop_observed':False,'desktop_executed':False,
              'proposal_digest':fingerprint,'steps':records,'state':'executing','observation':None}
    for step in proposal.steps:
        if cancelled():
            result['state']='cancelled'; return result
        if monotonic()-start >= timeout:
            result['state']='timed_out'; return result
        try:
            if step == 'open':backend.open(proposal.target)
            elif step == 'replace_text':backend.replace_text(proposal.target,proposal.text)
            else:
                observation=backend.read_back(proposal.target)
                from iris.integrations.ufo_notepad import verify
                if not verify({'text':proposal.text,'target':proposal.target.window},observation):
                    raise ValueError('Forged or mismatched observation.')
                result['observation']=observation
            records.append({'step':step,'state':'completed','simulated':True})
        except Exception:
            records.append({'step':step,'state':'failed','simulated':True})
            result['state']='failed'; return result
    if cancelled():result['state']='cancelled'
    elif monotonic()-start >= timeout:result['state']='timed_out'
    else:result['state']='verified'
    return result


class LiveWindowsAdapter:
    def __init__(self, *args, **kwargs):
        raise PermissionError('Live Windows automation is unavailable in M6.7.')
