"""Opening documents and websites by name: safe types only, first visit to a site asks, no hijacking."""
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from iris.desktop import open_targets
from iris.desktop.open_targets import OwnerSites, find_documents, open_document, site_url


class DocumentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "School").mkdir()
        (self.root / ".hidden").mkdir()
        (self.root / "AppData").mkdir()
        for name in ("School/History Essay Final.docx", "School/essay-notes.txt", "run_essay.exe",
                     "essay.lnk", "essay macro.docm", ".hidden/essay secret.docx", "AppData/essay cache.docx",
                     "Physics lab report.pdf"):
            (self.root / name).write_bytes(b"x")

    def test_only_safe_documents_outside_hidden_and_system_folders(self):
        names = sorted(p.name for p in find_documents("essay", [self.root]))
        self.assertEqual(names, ["History Essay Final.docx", "essay-notes.txt"])

    def test_every_word_must_match(self):
        self.assertEqual([p.name for p in find_documents("my lab report", [self.root])], ["Physics lab report.pdf"])
        self.assertEqual(find_documents("the door to new ideas", [self.root]), [])

    def test_open_refuses_programs_and_respects_lockdown(self):
        opener = mock.Mock()
        open_document(self.root / "Physics lab report.pdf", opener=opener)
        opener.assert_called_once()
        with self.assertRaises(ValueError):
            open_document(self.root / "run_essay.exe", opener=opener)
        from iris.security.guard import LockdownActive
        with mock.patch("iris.security.guard.ensure_not_locked", side_effect=LockdownActive("locked")):
            with self.assertRaises(LockdownActive):
                open_document(self.root / "Physics lab report.pdf", opener=opener)


class SiteTests(unittest.TestCase):
    def test_plain_addresses_only(self):
        self.assertEqual(site_url("youtube.com"), "https://youtube.com")
        self.assertEqual(site_url("https://moodle.concordia.ca/my"), "https://moodle.concordia.ca/my")
        for bad in ("javascript:alert(1)", "file:///C:/Windows", "https://user:pw@evil.test", "my essay",
                    "ftp://x.test", 'https://a.test/"onload', "cmd.exe", "notes.txt", "setup.bat"):
            self.assertIsNone(site_url(bad), bad)

    def test_school_sites_known_and_own_list_editable(self):
        with tempfile.TemporaryDirectory() as folder:
            sites = OwnerSites(folder)
            self.assertEqual(sites.match("Moodle")["name"], "Moodle")
            self.assertEqual(sites.match("the moodle website")["name"], "Moodle")
            self.assertFalse(sites.known("https://youtube.com"))
            sites.add("youtube.com", "https://youtube.com")
            self.assertTrue(sites.known("https://youtube.com/watch"))
            self.assertEqual(sites.match("youtube")["url"], "https://youtube.com")


class CommandTests(unittest.TestCase):
    def setUp(self):
        from iris.desktop.action_tools import DesktopActionTools
        from iris.desktop.commands import DesktopCommands
        from iris.terminal import load_config
        from tests.test_desktop_commands import InlineExecutor
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.asked, self.yes = [], True

        def approve(plan):
            from iris.tools import Approval
            self.asked.append(plan.confirmation_summary)
            return Approval(plan.id, self.yes)

        config = load_config({"IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_MODEL": "synthetic"})
        self.commands = DesktopCommands(config, self.temp.name, Path(self.temp.name), approve=approve)
        self.commands._actions = DesktopActionTools(Path(self.temp.name), approve=approve, executor_factory=InlineExecutor)
        self.opened = []
        for target, name in (("iris.desktop.open_targets.open_site", "site"),
                             ("iris.desktop.open_targets.open_document", "doc")):
            p = mock.patch(target, side_effect=lambda value, _n=name: self.opened.append((_n, str(value))))
            p.start()
            self.addCleanup(p.stop)
        for p in (mock.patch("iris.desktop.app_catalog.installed", return_value=()),):
            p.start()
            self.addCleanup(p.stop)
        self.docs = Path(self.temp.name) / "docs"
        self.docs.mkdir()
        (self.docs / "History Essay.docx").write_bytes(b"x")
        p = mock.patch("iris.desktop.open_targets.folders", return_value=[self.docs])
        p.start()
        self.addCleanup(p.stop)

    def test_a_new_site_opens_without_asking(self):
        # The owner's decision (2026-12-24): opening what they asked for never asks.
        self.assertIn("Opening youtube.com", self.commands.handle("open youtube.com")["reply"])
        self.commands.handle("open youtube")
        self.assertEqual(self.asked, [])
        self.assertEqual([o[0] for o in self.opened], ["site", "site"])

    def test_a_private_site_still_asks(self):
        self.commands.handle("open rbcroyalbank.com")
        self.assertEqual(len(self.asked), 1)
        self.assertEqual([o[0] for o in self.opened], ["site"])
    def test_known_school_site_opens_without_asking(self):
        self.commands.handle("go to Moodle")
        self.assertEqual(self.asked, [])
        self.assertEqual(self.opened, [("site", "https://moodle.concordia.ca/")])

    def test_a_document_by_name(self):
        reply = self.commands.handle("open my history essay")
        self.assertIn("History Essay.docx", reply["reply"])
        self.assertEqual(self.opened[0][0], "doc")

    def test_no_site_and_no_document_goes_to_the_conversation(self):
        self.assertIsNone(self.commands.handle("open the door to new ideas"))
        self.assertEqual(self.opened, [])

    def test_a_declined_private_site_does_not_open(self):
        self.yes = False
        with mock.patch("iris.desktop.app_catalog.installed", side_effect=AssertionError("slow app list read")):
            reply = self.commands.handle("open paypal.com")["reply"]
        self.assertEqual(reply, "Understood, sir. I didn't do that.")
        self.assertEqual(self.opened, [])
        self.assertFalse(OwnerSites(self.temp.name).known("https://paypal.com"))

    def test_private_names(self):
        from iris.desktop.commands import is_private
        for name in ("RBC Mobile Banking", "Bitwarden", "WhatsApp", "Outlook", "Gmail", "https://www.paypal.com", "Photos"):
            self.assertTrue(is_private(name), name)
        for name in ("Spotify", "Notepad", "Moodle", "Visual Studio Code", "youtube.com"):
            self.assertFalse(is_private(name), name)
        with mock.patch("iris.local_config.effective_environment", return_value={"IRIS_PRIVATE_APPS": "Discord"}):
            self.assertTrue(is_private("Discord"))

if __name__ == "__main__":
    unittest.main()
