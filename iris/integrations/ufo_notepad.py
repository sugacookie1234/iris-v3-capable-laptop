"""Explicit, session-only Microsoft UFO command-interface dry run.

No real Notepad is launched or inspected. This is not the UFO agent runtime.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

from iris.tools import (ToolRegistry, ToolExecutor, ToolSpec, ToolArgument, ArgumentType,
    AuthorityContext, AuthorityLevel, ToolCall, RequestOrigin, ResultStatus)
from iris.tools.evidence import result_summary

REVISION = 'eae3c0a8d168c47cb10df0652e293e092eda1078'


def validated_text(text):
    from iris.memory.redaction import contains_secret
    if type(text) is not str or not 1 <= len(text) <= 2000 or any(ord(c) < 32 and c not in '\n\t' for c in text):
        raise ValueError('Use 1–2000 printable characters.')
    text.encode('utf8')
    if contains_secret(text):
        raise ValueError('Credential-like content is not accepted.')
    return text


def expected(text, target):
    return {'target': target, 'before_sha256': hashlib.sha256(b'').hexdigest(),
        'after_sha256': hashlib.sha256(text.encode('utf8')).hexdigest(), 'characters': len(text),
        'simulated': True, 'desktop_observed': False, 'desktop_executed': False, 'revision': REVISION}


def simulate(text, target):
    validated_text(text)
    if len(target) != 32 or any(c not in '0123456789abcdef' for c in target):
        raise ValueError('Invalid simulation target')
    worker = Path(__file__).with_name('ufo_worker.py')
    with tempfile.TemporaryDirectory(prefix='iris-ufo-dry-run-') as folder:
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(HOME=folder, USERPROFILE=folder, TEMP=folder, TMP=folder)
        with tempfile.TemporaryFile() as output:
            process = subprocess.Popen([sys.executable, '-I', '-S', '-B', str(worker)],
                cwd=folder, env=env, stdin=subprocess.PIPE, stdout=output,
                stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            try:
                process.communicate(json.dumps({'text': text, 'target': target}).encode(), timeout=8)
                output.seek(0)
                raw = output.read(4097)
                if process.returncode or len(raw) > 4096:
                    raise ValueError('UFO component unavailable or failed validation')
                value = json.loads(raw)
                if not verify({'text': text, 'target': target}, value):
                    raise ValueError('Simulation observation mismatch')
                return value
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait()


def verify(arguments, value):
    wanted = expected(arguments['text'], arguments['target'])
    return (type(value) is dict and value == wanted
            and all(type(value[key]) is type(item) for key, item in wanted.items()))



def simulate_workflow(text, target):
    from iris.integrations.windows_adapter import EditorTarget, EditorProposal, SimulatedEditor, execute_editor
    proposal = EditorProposal(EditorTarget('iris.disposable-editor', target), text)
    return execute_editor(proposal, proposal.fingerprint(), SimulatedEditor(simulate))


def verify_workflow(arguments, value):
    from iris.integrations.windows_adapter import EditorTarget, EditorProposal
    proposal = EditorProposal(EditorTarget('iris.disposable-editor', arguments['target']), arguments['text'])
    wanted = {'mode':'simulation','desktop_observed':False,'desktop_executed':False,
        'proposal_digest':proposal.fingerprint(), 'state':'verified',
        'steps':[{'step':step,'state':'completed','simulated':True} for step in proposal.steps],
        'observation':expected(**arguments)}
    return type(value) is dict and json.dumps(value,sort_keys=True)==json.dumps(wanted,sort_keys=True)


class UfoNotepadSession:
    def __init__(self, runtime):
        self.runtime = runtime
        self.enabled = False
        self.proposal = None
        self.cancelled = False
        self.generation = 0

    def disable(self):
        self.generation += 1
        self.enabled = False
        self.proposal = None
        self.cancelled = True

    def command(self, command):
        parts = command.split(maxsplit=2)
        action = parts[1] if len(parts) > 1 else 'status'
        value = parts[2] if len(parts) > 2 else ''
        if action == 'disable':
            self.disable()
            return 'UFO dry run disabled. Pending proposal discarded.'
        if action == 'enable-dry-run':
            generation = self.generation
            if self.runtime.approve('Enable the UFO Notepad simulation for this session? It uses a fresh in-memory document only. No real app, files, desktop observation, provider or credentials are available.', cancelled=lambda: self.generation != generation or self.runtime._closed) and self.generation == generation and not self.runtime._closed:
                self.enabled = True
                self.cancelled = False
                self.proposal = None
                return 'UFO simulation enabled for this session only. Preview with /ufo preview <JSON string>. Real desktop control remains unavailable.'
            return 'UFO simulation enablement declined.'
        if action == 'status':
            return ('UFO dry run is enabled.' if self.enabled else 'UFO dry run is disabled by default.') + ' This is a pinned UFO command-interface simulation, not a live desktop agent. /ufo enable-dry-run requires approval; /ufo disable discards its proposal.'
        if not self.enabled or self.cancelled:
            raise ValueError('Enable the session-only simulation first.')
        if action == 'preview':
            self.proposal = None
            text = validated_text(json.loads(value))
            target = uuid4().hex
            digest = hashlib.sha256(json.dumps({'text': text, 'target': target, 'revision': REVISION}, sort_keys=True).encode()).hexdigest()
            self.proposal = {'id': uuid4().hex, 'target': target, 'text': text, 'digest': digest}
            return ('SIMULATION PREVIEW ONLY\nSteps: open, replace_text, read_back.\nTarget: fresh in-memory Notepad document ' + target
                + '\nBefore: empty\nExact proposed text (JSON): ' + json.dumps(text)
                + '\nNo app launched, keys sent, files saved or tests run.\nApprove this one simulation: /ufo approve '
                + self.proposal['id'] + ' ' + digest)
        if action != 'approve':
            raise ValueError('Unknown UFO dry-run command.')
        identifier, digest = value.split()
        proposal = self.proposal
        if proposal is None or identifier != proposal['id'] or digest != proposal['digest']:
            raise ValueError('No matching current simulation proposal.')
        # Single use even on denial, cancellation or failure; no implicit retries.
        self.proposal = None
        registry = ToolRegistry()
        registry.register(ToolSpec('ufo_notepad_simulation', 'Simulate exact text in a fresh in-memory Notepad; no desktop action',
            AuthorityLevel.YELLOW, True, (), ('ufo.simulate',), 15,
            (ToolArgument('text', 'Exact simulated text', ArgumentType.STRING),
             ToolArgument('target', 'Fresh simulation ID, never a window handle', ArgumentType.STRING)), False),
            simulate_workflow, verify=verify_workflow)
        executor = ToolExecutor(registry)
        executor.observer = self.runtime.action_history
        self.runtime.action_history.register(executor.specifications())
        result = executor.execute(ToolCall('ufo_notepad_simulation', {'text': proposal['text'], 'target': proposal['target']}, RequestOrigin.USER),
            authority=AuthorityContext(permissions=frozenset({'ufo.simulate'})),
            approve=lambda plan: self.runtime._tool_approval(plan, cancelled=lambda: self.cancelled),
            cancelled=lambda: self.cancelled, require_audit=True, correlation_id=uuid4().hex)
        if self.cancelled or result.status != ResultStatus.SUCCESS or not result_summary(result, self.runtime.action_history)[1]['supported']:
            return 'Simulation did not produce a verified receipt. No real desktop action is available. Create a new preview before retrying.'
        return ('UFO in-memory simulation verified. Receipt: ' + result.receipt_id
            + '\nSimulated output SHA-256: ' + result.value['observation']['after_sha256']
            + '\nSimulated steps verified: open, replace_text, read_back.\nReal Notepad observed: no. Desktop actions executed: no. Files saved: no. Provider calls: no.')
