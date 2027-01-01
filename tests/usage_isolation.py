"""Keep tests from writing to the owner's real provider usage budget (.local/provider_usage.sqlite3).

Use from a test module:  from tests.usage_isolation import setUpModule  # noqa: F401
"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from iris.usage import ProviderUsage

_HIGH_LIMITS = {'IRIS_PROVIDER_LIMIT_HOUR': '10000', 'IRIS_PROVIDER_LIMIT_DAY': '10000',
                'IRIS_PROVIDER_LIMIT_SESSION': '10000',
                'IRIS_FREE_PROVIDERS': 'example.invalid,api.groq.com,fast.invalid,deep.invalid,chairman.invalid,provider.invalid'}


def setUpModule():
    temporary = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(temporary.cleanup)
    replacement = patch('iris.usage.default_usage',
                        return_value=ProviderUsage(Path(temporary.name) / 'usage.sqlite3', _HIGH_LIMITS))
    replacement.start()
    unittest.addModuleCleanup(replacement.stop)
