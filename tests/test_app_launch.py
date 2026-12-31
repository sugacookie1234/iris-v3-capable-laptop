"""Opening installed apps: Start list only, ask once, then the owner's list; no shells or scripts."""
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from iris.desktop import app_catalog
from iris.desktop.app_catalog import OwnerApps, _allowed, launch, match

START = (
    {"name": "Spotify", "app_id": "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"},
    {"name": "Word", "app_id": "Microsoft.Office.WINWORD.EXE.15"},
    {"name": "Sticky Notes", "app_id": "Microsoft.MicrosoftStickyNotes_8wekyb3d8bbwe!App"},
    {"name": "Sticky Notes (new)", "app_id": "Microsoft.OneNote.StickyNotes"},
    {"name": "Google Chrome", "app_id": "Chrome"},
)


class CatalogTests(unittest.TestCase):
    def test_matching(self):
        self.assertEqual([a["name"] for a in match("spotify", START)], ["Spotify"])
        self.assertEqual([a["name"] for a in match("the Word app", START)], ["Word"])
        self.assertEqual(len(match("sticky notes", START)), 1)          # exact name wins
        self.assertEqual(match("the door", START), [])
        self.assertEqual(match("", START), [])

    def test_shells_admin_tools_and_scripts_are_never_openable(self):
        for name, app_id in (("Windows PowerShell", "{1AC14E77}\\WindowsPowerShell\\v1.0\\powershell.exe"),
                             ("Command Prompt", "{1AC14E77}\\cmd.exe"), ("Registry Editor", "regedit"),
                             ("Uninstall Anki", "C:\\Anki\\uninstall.exe"), ("Python 3.13 (64-bit)", "C:\\Python313\\python.exe"),
                             ("Backup script", "C:\\tools\\backup.bat"), ("Git Bash", "Git.Bash"),
                             ("Run", "Microsoft.Windows.Shell.RunDialog"), ("Event Viewer", "eventvwr.msc")):
            self.assertFalse(_allowed(name, app_id), name)
        self.assertTrue(_allowed("Spotify", START[0]["app_id"]))
        self.assertFalse(_allowed("Spotify", 'x" & calc'))               # no quoting tricks

    def test_launch_is_explorer_with_one_app_id_and_respects_lockdown(self):
        popen = mock.Mock()
        launch(START[0], popen=popen)
        args, kwargs = popen.call_args
        self.assertTrue(args[0][0].lower().endswith("explorer.exe"))
        self.assertEqual(args[0][1:], ["shell:AppsFolder\\" + START[0]["app_id"]])
        self.assertIs(kwargs["shell"], False)
        from iris.security.guard import LockdownActive
        with mock.patch("iris.security.guard.ensure_not_locked", side_effect=LockdownActive("locked")):
            with self.assertRaises(LockdownActive):
                launch(START[0], popen=popen)
        self.assertEqual(popen.call_count, 1)

    def test_owner_list_is_plain_editable_json_and_ignores_bad_entries(self):
        with tempfile.TemporaryDirectory() as folder:
            apps = OwnerApps(folder)
            apps.add(START[0])
            (Path(folder) / "apps.json").write_text(
                '{"apps": [{"name": "Spotify", "app_id": "SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"},'
                ' {"name": "Command Prompt", "app_id": "cmd.exe"}]}', encoding="utf-8")
            self.assertEqual([a["name"] for a in apps.list()], ["Spotify"])   # hand-added shell ignored
            self.assertTrue(apps.remove("spotify"))
            self.assertEqual(apps.list(), [])


class CommandTests(unittest.TestCase):
    def setUp(self):
        from iris.desktop.commands import DesktopCommands
        from iris.terminal import load_config
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        config = load_config({"IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_MODEL": "synthetic"})
        self.asked = []
        self.answer_yes = True

        def approve(plan):
            from iris.tools import Approval
            self.asked.append(plan.confirmation_summary)
            return Approval(plan.id, self.answer_yes)

        self.commands = DesktopCommands(config, self.temp.name, Path(self.temp.name), approve=approve)
        from iris.desktop.action_tools import DesktopActionTools
        from tests.test_desktop_commands import InlineExecutor  # the fake launch stays in this process
        patches = [mock.patch.object(app_catalog, "installed", return_value=START),
                   mock.patch("iris.desktop.action_tools._open_installed_app",
                              side_effect=lambda app_name, app_id: {"action": "open_app", "app": app_name, "name": app_name,
                                                                "state": "requested", "verified": False,
                                                                "detail": f"Opening {app_name}."})]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.commands._actions = DesktopActionTools(Path(self.temp.name), approve=approve,
                                                    executor_factory=InlineExecutor)

    def say(self, text):
        return self.commands.handle(text)

    def test_opens_without_asking_and_remembers(self):
        # The owner's decision (2026-12-24): opening what they asked for never asks.
        self.assertIn("Opening Spotify", self.say("open Spotify")["reply"])
        self.say("open spotify")
        self.assertEqual(self.asked, [])
        self.assertIn("Spotify", self.say("show my apps")["reply"])

    def test_a_private_app_asks_and_a_no_opens_nothing(self):
        self.answer_yes = False
        with mock.patch("iris.local_config.effective_environment", return_value={"IRIS_PRIVATE_APPS": "word"}):
            reply = self.say("open Word")
        self.assertEqual(len(self.asked), 1)
        self.assertNotIn("Opening", reply["reply"])
        self.assertEqual(OwnerApps(self.temp.name).list(), [])
    def test_unknown_names_go_to_the_conversation_and_ambiguity_asks(self):
        self.assertIsNone(self.say("open the door to new ideas"))
        self.assertIsNone(self.say("open powershell"))
        self.assertIn("Which one", self.say("open sticky")["reply"])
        self.assertEqual(self.asked, [])

    def test_removal_takes_it_off_the_list(self):
        self.say("open Spotify")
        self.say("remove spotify from my apps")
        self.assertNotIn("Spotify", self.say("show my apps")["reply"])

if __name__ == "__main__":
    unittest.main()
