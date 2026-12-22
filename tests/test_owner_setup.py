"""The owner setup check: honest per-item status, no secrets, nothing changed with --check."""
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from iris import owner_setup


class AboutMeCheckTests(unittest.TestCase):
    def note(self, body):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        (Path(folder.name) / "IRIS").mkdir()
        (Path(folder.name) / "IRIS" / "About me.md").write_text(body, encoding="utf-8")
        return {"IRIS_OBSIDIAN_VAULT": folder.name}

    def test_an_empty_people_section_is_still_to_do(self):
        env = self.note("# About me\n## Who I am\n- CS student\n\n## People\n<!-- e.g. Dr Lee -->\n\n## Goals\n- Jobs\n")
        status, message = owner_setup.check_about_me(env)
        self.assertEqual(status, owner_setup.LEFT)
        self.assertIn("People", message)

    def test_a_filled_note_works(self):
        env = self.note("# About me\n## People\n- Dr Lee: COMP 248 professor\n")
        self.assertEqual(owner_setup.check_about_me(env)[0], owner_setup.OK)

    def test_missing_vault_or_note(self):
        self.assertEqual(owner_setup.check_about_me({})[0], owner_setup.LEFT)
        self.assertEqual(owner_setup.check_about_me({"IRIS_OBSIDIAN_VAULT": "Z:/nowhere"})[0], owner_setup.LEFT)


class CheckOnlyTests(unittest.TestCase):
    def test_check_mode_never_runs_a_setup_command_or_asks(self):
        checks = [("Email", lambda env: (owner_setup.LEFT, "none"), ("iris.mail", "--set-account"))]
        with mock.patch.object(owner_setup, "CHECKS", checks), \
             mock.patch.object(owner_setup, "_environment", return_value={}), \
             mock.patch.object(owner_setup, "_run") as run, \
             mock.patch("builtins.input") as asked, \
             mock.patch("builtins.print"):
            owner_setup.main(["--check"])
        run.assert_not_called()
        asked.assert_not_called()

    def test_a_failing_check_is_reported_not_raised(self):
        def broken(env):
            raise RuntimeError("secret-value-123")
        printed = []
        with mock.patch.object(owner_setup, "CHECKS", [("Thing", broken, None)]), \
             mock.patch.object(owner_setup, "_environment", return_value={}), \
             mock.patch("builtins.print", side_effect=lambda *a, **k: printed.append(" ".join(map(str, a)))):
            owner_setup.main(["--check"])
        text = "\n".join(printed)
        self.assertIn("Check failed (RuntimeError)", text)
        self.assertNotIn("secret-value-123", text)    # exception text is never shown

    def test_mail_check_without_accounts(self):
        self.assertEqual(owner_setup.check_mail({})[0], owner_setup.LEFT)

    def test_calendar_check_without_links(self):
        self.assertEqual(owner_setup.check_calendars({})[0], owner_setup.LEFT)


if __name__ == "__main__":
    unittest.main()
