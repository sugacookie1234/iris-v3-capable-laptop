import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from iris.desktop.runtime import DesktopRuntime
from iris.integrations.ufo_notepad import UfoNotepadSession, simulate, expected, verify, validated_text
from tests import test_brain_engine as fixtures


class UfoNotepadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        brain, self.fast, _ = fixtures.BrainEngineTests().make_brain()
        self.app = DesktopRuntime(settings={'IRIS_MODEL': 'synthetic',
            'IRIS_PROVIDER_URL': 'http://127.0.0.1:9', 'IRIS_AUTO_ORGANIZE_ENABLED': 'false'},
            data_dir=Path(self.temp.name)/'data', brain=brain)
        self.addCleanup(self.app.close)

    def command(self, text, approve=True, mode='auto'):
        with patch.object(self.app, 'approve', return_value=approve):
            return self.app.chat(text, mode=mode)['reply']

    def proposal(self, text='Hello from IRIS.'):
        self.command('/ufo enable-dry-run')
        preview = self.command('/ufo preview ' + json.dumps(text))
        return preview, self.app._ufo_notepad.proposal.copy()

    def test_default_off_no_provider(self):
        self.assertIn('disabled', self.command('/ufo'))
        self.assertIn('could not', self.command('/ufo preview "hello"'))
        self.assertEqual(self.fast.requests, [])
        self.assertEqual(self.app.action_history.rows(), [])

    def test_denied_enablement(self):
        self.assertIn('declined', self.command('/ufo enable-dry-run', False))
        self.assertFalse(self.app._ufo_notepad.enabled)

    def test_exact_preview_does_not_execute(self):
        preview, proposal = self.proposal('Hello\nNotepad')
        self.assertIn(json.dumps('Hello\nNotepad'), preview)
        self.assertIn(proposal['digest'], preview)
        self.assertEqual(self.app.action_history.rows(), [])
        self.assertEqual(self.app.history, [])

    def test_actual_component_and_verified_receipt(self):
        _, p = self.proposal()
        answer = self.command('/ufo approve ' + p['id'] + ' ' + p['digest'])
        self.assertIn('in-memory simulation verified', answer)
        self.assertIn('Real Notepad observed: no', answer)
        self.assertEqual(len(self.app.action_history.rows()), 1)
        self.assertEqual(self.fast.requests, [])
        self.assertEqual(self.app.history, [])

    def test_denial_is_single_use(self):
        _, p = self.proposal()
        command = '/ufo approve ' + p['id'] + ' ' + p['digest']
        self.assertIn('did not produce', self.command(command, False))
        self.assertIn('could not', self.command(command))
        self.assertEqual(len(self.app.action_history.rows()), 1)

    def test_wrong_digest_cannot_execute(self):
        _, p = self.proposal()
        self.assertIn('could not', self.command('/ufo approve ' + p['id'] + ' ' + '0'*64))
        self.assertEqual(self.app.action_history.rows(), [])

    def test_replacement_invalidates_previous_preview(self):
        _, old = self.proposal()
        self.command('/ufo preview "different"')
        self.assertIn('could not', self.command('/ufo approve ' + old['id'] + ' ' + old['digest']))

    def test_invalid_preview_discards_previous(self):
        self.proposal()
        self.command('/ufo preview {"command":"run_shell"}')
        self.assertIsNone(self.app._ufo_notepad.proposal)

    def test_disable_and_restart_drop_authority(self):
        self.proposal()
        self.command('/ufo disable')
        self.assertFalse(self.app._ufo_notepad.enabled)
        self.assertIsNone(self.app._ufo_notepad.proposal)
        self.assertFalse(UfoNotepadSession(self.app).enabled)

    def test_council_cannot_receive_private_command(self):
        self.assertIn('automatic', self.command('/ufo preview "private fixture"', mode='council'))
        self.assertEqual(self.fast.requests, [])

    def test_cancel_and_shutdown_revoke_authority(self):
        self.proposal()
        self.command('/ufo cancel')
        self.assertFalse(self.app._ufo_notepad.enabled)
        self.proposal()
        self.app.close()
        self.assertFalse(self.app._ufo_notepad.enabled)

    def test_cancel_during_enable_approval_cannot_reenable(self):
        self.command('/ufo')
        def cancel_then_approve(*args, **kwargs):
            self.app._ufo_notepad.disable()
            return True
        with patch.object(self.app, 'approve', side_effect=cancel_then_approve):
            answer = self.app.chat('/ufo enable-dry-run')['reply']
        self.assertIn('declined', answer)
        self.assertFalse(self.app._ufo_notepad.enabled)

    def test_shutdown_during_enable_approval_cannot_reenable(self):
        def close_then_approve(*args, **kwargs):
            self.app.close()
            return True
        with patch.object(self.app, 'approve', side_effect=close_then_approve):
            answer = self.app.chat('/ufo enable-dry-run')['reply']
        self.assertIn('declined', answer)
        self.assertFalse(self.app._ufo_notepad.enabled)

    def test_invalid_content_and_target(self):
        for value in ('', 'x'*2001, '\x00', {'text': 'hello'}, 'api_key = "sk-'+'a'*30+'"'):
            with self.subTest(value=type(value).__name__), self.assertRaises(ValueError):
                validated_text(value)
        with self.assertRaises(ValueError):
            simulate('hello', 'personal-window')

    def test_real_worker_observation(self):
        self.assertEqual(simulate('Hello\nworld', 'a'*32), expected('Hello\nworld', 'a'*32))

    def test_verifier_rejects_changed_or_desktop_claims(self):
        args = {'text': 'hello', 'target': 'a'*32}
        good = expected(**args)
        self.assertTrue(verify(args, good))
        for key, value in [('simulated', 1), ('desktop_executed', True), ('after_sha256', '0'*64), ('target', 'b'*32)]:
            self.assertFalse(verify(args, dict(good, **{key: value})))

    def test_corrupted_component_fails_even_with_modified_manifest(self):
        import iris.integrations.ufo_notepad as adapter
        source = Path(adapter.__file__).parent
        target = Path(self.temp.name)/'component'
        (target/'vendor/ufo').mkdir(parents=True)
        shutil.copyfile(source/'ufo_worker.py', target/'ufo_worker.py')
        changed = b'raise RuntimeError("changed component")'
        (target/'vendor/ufo/basic.py').write_bytes(changed)
        (target/'vendor/ufo/manifest.json').write_text(json.dumps({
            'revision': adapter.REVISION, 'sha256': hashlib.sha256(changed).hexdigest()}))
        with patch.object(adapter, '__file__', str(target/'ufo_notepad.py')):
            with self.assertRaises(ValueError):
                adapter.simulate('hello', 'a'*32)

    def test_audit_unavailable_prevents_worker(self):
        _, p = self.proposal()
        with patch.object(self.app.action_history, 'begin', side_effect=OSError('unavailable')):
            answer = self.command('/ufo approve ' + p['id'] + ' ' + p['digest'])
        self.assertIn('did not produce', answer)


if __name__ == '__main__':
    unittest.main()
