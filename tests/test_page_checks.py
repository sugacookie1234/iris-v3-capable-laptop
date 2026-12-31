"""Run the interface's Node checks (tests/*.cjs) with the Python suite.

desktop_app_check.cjs had been failing unnoticed because nothing ran it (found 2026-12-30).
hud_browser_check.cjs needs a real browser and stays a manual check.
"""
from pathlib import Path
import shutil
import subprocess
import unittest

TESTS = Path(__file__).resolve().parent
MANUAL = {"hud_browser_check.cjs"}


@unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
class PageChecks(unittest.TestCase):
    def test_every_page_check_passes(self):
        checks = sorted(p for p in TESTS.glob("*.cjs") if p.name not in MANUAL)
        self.assertGreater(len(checks), 10)
        for check in checks:
            with self.subTest(check.name):
                done = subprocess.run([shutil.which("node"), str(check)], capture_output=True, text=True,
                                      encoding="utf-8", errors="replace", timeout=120, cwd=TESTS.parent)
                self.assertEqual(done.returncode, 0, (done.stdout + done.stderr)[-1500:])


if __name__ == "__main__":
    unittest.main()
