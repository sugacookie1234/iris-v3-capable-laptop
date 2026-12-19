import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from iris.local_temp import keep_temp_local


class KeepTempLocalTests(unittest.TestCase):
    def test_routes_temp_and_caches_under_local(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('HF_HOME', None)
            os.environ.pop('PIP_CACHE_DIR', None)
            try:
                temp = keep_temp_local(Path(root))
                expected = Path(root) / '.local' / 'tmp'
                self.assertEqual(temp, expected)
                self.assertTrue(expected.is_dir())
                self.assertEqual(os.environ['TEMP'], str(expected))
                self.assertEqual(os.environ['TMP'], str(expected))
                self.assertEqual(Path(tempfile.gettempdir()), expected)
                self.assertEqual(os.environ['HF_HOME'], str(Path(root) / '.local' / 'huggingface'))
                self.assertEqual(os.environ['PIP_CACHE_DIR'], str(Path(root) / '.local' / 'pip-cache'))
            finally:
                tempfile.tempdir = None

    def test_keeps_explicit_cache_overrides(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.dict(
                os.environ, {'HF_HOME': 'X:/models', 'PIP_CACHE_DIR': 'X:/pip'}):
            try:
                keep_temp_local(Path(root))
                self.assertEqual(os.environ['HF_HOME'], 'X:/models')
                self.assertEqual(os.environ['PIP_CACHE_DIR'], 'X:/pip')
            finally:
                tempfile.tempdir = None


if __name__ == '__main__':
    unittest.main()
