"""Pinned UFO command interface, applied only to a fresh in-memory document."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

REVISION = 'eae3c0a8d168c47cb10df0652e293e092eda1078'
SOURCE_SHA256 = 'a6e88684ccc4f51636f9f9da3f2776b2b3a2e84d877c6017eb7cc194286cde4b'


def main():
    request = json.loads(sys.stdin.buffer.readline(16385))
    if (type(request) is not dict or set(request) != {'text', 'target'}
            or type(request['text']) is not str or len(request['text']) > 2000
            or type(request['target']) is not str or len(request['target']) != 32):
        raise ValueError('Invalid bounded simulation request')
    source = Path(__file__).parent / 'vendor/ufo/basic.py'
    manifest = json.loads(source.with_name('manifest.json').read_text(encoding='utf8'))
    if (manifest['revision'] != REVISION or manifest['sha256'] != SOURCE_SHA256
            or hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256):
        raise ValueError('Pinned component mismatch')
    stdlib = Path(os.__file__).resolve().parent

    def guard(event, args):
        if event.startswith(('socket.', 'subprocess.', 'os.system', 'os.spawn', 'ctypes.')):
            raise PermissionError('Simulation has no desktop or network authority')
        if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
            path = Path(os.fsdecode(args[0])).resolve()
            mode, flags = args[1:3]
            if (isinstance(mode, str) and any(c in mode for c in 'wax+')) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                raise PermissionError('No file writes')
            if path != source.resolve() and not path.is_relative_to(stdlib):
                raise PermissionError('No owner data access')
    sys.addaudithook(guard)
    spec = importlib.util.spec_from_file_location('iris_pinned_ufo_basic', source)
    component = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(component)

    class MemoryNotepad(component.ReceiverBasic):
        _command_registry = {}
        def __init__(self):
            self.text = ''

    class ReplaceText(component.CommandBasic):
        @classmethod
        def name(cls):
            return 'replace_text_in_simulation'

        def execute(self):
            self.receiver.text = self.params['text']

    receiver = MemoryNotepad()
    receiver.register_command(ReplaceText.name(), ReplaceText)
    before = receiver.text
    receiver.command_registry[ReplaceText.name()](receiver, {'text': request['text']}).execute()
    digest = lambda text: hashlib.sha256(text.encode('utf8')).hexdigest()
    print(json.dumps({'target': request['target'], 'before_sha256': digest(before),
        'after_sha256': digest(receiver.text), 'characters': len(receiver.text),
        'simulated': True, 'desktop_observed': False, 'desktop_executed': False,
        'revision': REVISION}))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        sys.exit(1)
