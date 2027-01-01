"""A whole disposable IRIS folder through the encrypted backup and back, on another (simulated) Windows account."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from cryptography.fernet import Fernet
from iris import backup
from iris.desktop.reminder_service import ReminderService
from iris.goals.store import GoalStore
from iris.jobs import ApplicationStore
from iris.memory.journal import Journal
from iris.tasks.store import TaskStore
from iris.watch import WatchStore, check_once

PASSPHRASE = "synthetic recovery phrase only"
SPOKEN = "Synthetic reminder about the violet lighthouse"


def rows(path, query):
    with closing(sqlite3.connect(path)) as db:
        return db.execute(query).fetchall()


class FullBackupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source, self.target, self.archive = self.root / "source", self.root / "restored", self.root / "backup.iris"
        self.source.mkdir()
        # Two Windows accounts, simulated: what one protects the other cannot open.
        self.here, self.there = Fernet(Fernet.generate_key()), Fernet(Fernet.generate_key())
        cipher = patch("iris.backup._cipher", return_value=Fernet(Fernet.generate_key()))  # tests/test_backup.py covers scrypt
        cipher.start()
        self.addCleanup(cipher.stop)
        self.when = datetime.now(timezone.utc) - timedelta(days=1)
        with self.account(self.here):
            Journal(self.source / "conversation_journal.sqlite3", clock=lambda: self.when).add(
                "Tell me about the violet lighthouse", SPOKEN, "yesterday")
        with TaskStore(self.source / "tasks.sqlite3") as store:
            self.task = store.create("Synthetic lighthouse task")
        with GoalStore(self.source / "goals.sqlite3") as store:
            store.create("Synthetic lighthouse goal")
        WatchStore(self.source / "monitors.sqlite3").create(sender="synthetic.person@example.com", words="Lighthouse")
        ApplicationStore(self.source / "jobs.sqlite3").track(company="Synthetic Lighthouses", role="Keeper")
        ReminderService(self.source, {"IRIS_TIMEZONE": "UTC"})
        with closing(sqlite3.connect(self.source / "reminders.sqlite3")) as db, db:
            db.executemany("INSERT INTO reminders (id,kind,entity_id,title,due_at,due,created,state,sms_state) "
                           "VALUES (?,'task',?,?,?,?,?,'pending',?)",
                           [(state * 8, state, "Synthetic lighthouse reminder", self.when.isoformat(),
                             self.when.timestamp(), self.when.timestamp(), state) for state in ("queued", "sending")])
        (self.source / "config.dpapi").write_bytes(b"synthetic-credential-never-export")
        self.before = {p.name: p.read_bytes() for p in self.source.iterdir()}

    def account(self, fernet):
        return patch.multiple("iris.desktop.secrets", protect=fernet.encrypt, unprotect=fernet.decrypt)

    def create(self):
        with self.account(self.here):
            return backup.create(self.source, self.archive, PASSPHRASE, app_stopped=True)

    def restore(self):
        with self.account(self.there):
            return backup.restore(self.archive, self.target, PASSPHRASE, app_stopped=True)

    def test_every_store_comes_back_and_the_original_is_untouched(self):
        self.assertEqual(set(self.create()), {"tasks.sqlite3", "goals.sqlite3", "jobs.sqlite3", "monitors.sqlite3",
                                              "reminders.sqlite3", "conversation_journal.sqlite3"})
        self.restore()
        self.assertEqual({p.name: p.read_bytes() for p in self.source.iterdir()}, self.before)
        with TaskStore(self.target / "tasks.sqlite3") as store:
            self.assertEqual([t.id for t in store.list()], [self.task.id])
        with self.account(self.there):  # sealed again for the new account, with its own key
            recalled = Journal(self.target / "conversation_journal.sqlite3").recall("What did you say yesterday?", "today")
        self.assertIn(SPOKEN, recalled)
        self.assertNotEqual((self.target / "conversation_journal.key").read_bytes(), self.before["conversation_journal.key"])
        self.assertEqual(rows(self.target / "reminders.sqlite3", "SELECT DISTINCT title FROM reminders"),
                         [("Synthetic lighthouse reminder",)])
        self.assertIn("Conversation history: 1", backup.report(self.target))
        self.assertIn("Notes jobs and job applications: 0 notes jobs, 1 applications", backup.report(self.target))
        self.assertIn("Memories and business projects: none", backup.report(self.target))

    def test_restored_records_start_nothing(self):
        with closing(sqlite3.connect(self.source / "jobs.sqlite3")) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS notes_jobs (id TEXT, status TEXT, stage TEXT, topic BLOB, result BLOB)")
            db.execute("INSERT INTO notes_jobs (id,status,stage,topic) VALUES ('j','queued','queued',?)",
                       (self.here.encrypt(b"topic"),))
        self.create()
        self.restore()
        watches = WatchStore(self.target / "monitors.sqlite3")
        self.assertEqual(watches.active(), [])
        self.assertEqual(watches.list()["watches"][0]["watching_for"],
                         "email from synthetic.person@example.com about 'Lighthouse'")  # the definition is still there
        contacted = []
        check_once(watches, {1: object()}, search=lambda *a, **k: contacted.append(a) or [], alert=lambda *a: contacted.append(a))
        self.assertEqual(contacted, [])
        self.assertEqual(rows(self.target / "reminders.sqlite3", "SELECT DISTINCT sms_state FROM reminders"), [("suppressed",)])
        self.assertEqual(rows(self.target / "jobs.sqlite3", "SELECT status FROM notes_jobs"), [("interrupted",)])

    def test_no_readable_conversation_or_credential_leaves_the_folder(self):
        written = []
        original = Path.write_bytes

        def watch(path, data):
            written.append(bytes(data))
            return original(path, data)
        self.create()
        with patch.object(Path, "write_bytes", new=watch):
            self.restore()
        self.assertTrue(written)
        for data in (*written, self.archive.read_bytes()):
            self.assertNotIn(b"violet lighthouse", data)
            self.assertNotIn(b"synthetic-credential-never-export", data)
        self.assertFalse((self.target / "config.dpapi").exists())

    def test_lost_or_foreign_journal_key_stops_with_a_reason_and_publishes_nothing(self):
        key = self.source / "conversation_journal.key"
        for content in (None, self.here.encrypt(Fernet.generate_key())):
            key.unlink(missing_ok=True)
            if content:
                key.write_bytes(content)
            with self.assertRaisesRegex(backup.BackupError, "conversation"):
                self.create()
            self.assertFalse(self.archive.exists())

    def test_newer_store_layout_is_refused(self):
        with closing(sqlite3.connect(self.source / "tasks.sqlite3")) as db:
            db.execute("PRAGMA user_version=2")
        with self.assertRaisesRegex(backup.BackupError, "Tasks come from a newer IRIS"):
            self.create()

    def test_restoring_twice_never_merges_or_overwrites(self):
        self.create()
        self.restore()
        first = {p.name: p.read_bytes() for p in self.target.iterdir()}
        with self.assertRaisesRegex(backup.BackupError, "new destination"):
            self.restore()
        self.assertEqual({p.name: p.read_bytes() for p in self.target.iterdir()}, first)

    def test_missing_encryption_dependency_leaves_everything_alone(self):
        with patch("iris.backup._cipher", side_effect=ImportError("synthetic: cryptography is missing")):
            with self.assertRaises(ImportError):
                self.create()
        self.assertFalse(self.archive.exists())
        self.assertEqual({p.name: p.read_bytes() for p in self.source.iterdir()}, self.before)


if __name__ == "__main__":
    unittest.main()
