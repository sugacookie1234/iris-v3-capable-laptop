"""IRIS mail end to end over a real IMAP socket (synthetic local server, real imaplib client)."""
from email.message import EmailMessage
from email.utils import format_datetime
from datetime import datetime, timedelta, timezone
import unittest

from iris import mail
from tests.imap_server import IMAPTestServer, Mailbox

NOW = datetime(2026, 12, 20, 15, 0, tzinfo=timezone.utc)


def message(sender, subject, body, *, days_ago=1, msgid=None):
    item = EmailMessage()
    item["From"], item["To"], item["Subject"] = sender, "owner@example.test", subject
    item["Date"] = format_datetime(NOW - timedelta(days=days_ago))
    item["Message-ID"] = msgid or f"<{abs(hash(subject))}@example.test>"
    item.set_content(body)
    return item.as_bytes().replace(b"\n", b"\r\n").replace(b"\r\r\n", b"\r\n")


class MailWireTests(unittest.TestCase):
    def setUp(self):
        self.box = Mailbox()
        self.box.add(message("Dr Lee <lee@school.test>", "COMP 248 assignment 3", "Due Friday at noon."))
        self.box.add(message("Shop <news@shop.test>", "Sale", "50% off.", days_ago=2), flags=["\\Seen"])
        self.box.add(message("Old <old@x.test>", "Ancient", "Long ago.", days_ago=60))
        self.box.add(message("Café Owner <cafe@x.test>", "Réservation confirmée", "Merci, à bientôt."))
        self.server = IMAPTestServer(self.box).__enter__()
        self.addCleanup(self.server.__exit__)
        self.accounts = {1: mail.MailAccount(1, self.box.user, "imap.example.test", 993, "password", self.box.password)}

    def search(self, **kw):
        return mail.search(self.accounts, factory=self.server.factory, today=NOW, zone="UTC", **kw)

    def test_search_reads_recent_mail_without_marking_anything_read(self):
        result = self.search(days=14)
        subjects = [m["subject"] for m in result["messages"]]
        self.assertIn("COMP 248 assignment 3", subjects)
        self.assertNotIn("Ancient", subjects)                   # outside 14 days
        self.assertIn("EXAMINE", self.box.log)                   # read-only inbox
        self.assertFalse({"STORE", "UID STORE", "EXPUNGE"} & set(self.box.log))
        self.assertTrue(all("\\Seen" not in m.flags for m in self.box.messages if m.uid == 1))

    def test_sender_and_unread_filters_work_on_the_wire(self):
        self.assertEqual([m["subject"] for m in self.search(sender="lee@school.test")["messages"]],
                         ["COMP 248 assignment 3"])
        self.assertNotIn("Sale", [m["subject"] for m in self.search(unread_only=True)["messages"]])

    def test_flags_are_read_when_the_server_sends_them_after_the_body(self):
        self.box.flags_after_body = True
        seen = {m["subject"]: m for m in self.search()["messages"]}
        self.assertEqual(seen["Sale"]["unread"], False)
        self.assertEqual(seen["COMP 248 assignment 3"]["unread"], True)

    def test_non_ascii_search_text_does_not_crash(self):
        result = self.search(query="Réservation")
        self.assertEqual([m["subject"] for m in result["messages"]], ["Réservation confirmée"])

    def test_two_non_ascii_criteria_are_both_applied(self):
        found = self.search(query="Réservation", sender="Café")["messages"]
        self.assertEqual([m["subject"] for m in found], ["Réservation confirmée"])
        self.assertEqual(self.search(query="Réservation", sender="Crème")["messages"], [])

    def test_read_returns_the_body(self):
        first = self.search(sender="lee@school.test")["messages"][0]
        full = mail.read(self.accounts, id=first["id"], zone="UTC", factory=self.server.factory)
        self.assertIn("Due Friday at noon.", full["body"])

    def test_draft_is_appended_to_drafts_and_never_sent(self):
        result = mail.save_draft(self.accounts, to="lee@school.test", subject="Re: COMP 248 assignment 3",
                                 body="Thank you, I'll submit by Friday.", reply_to_sender="lee@school.test",
                                 factory=self.server.factory)
        self.assertFalse(result["sent"])
        drafts = [m for m in self.box.messages if m.folder == "Drafts"]
        self.assertEqual(len(drafts), 1)
        self.assertIn("\\Draft", drafts[0].flags)
        self.assertIn(b"In-Reply-To:", drafts[0].raw)            # threaded to Dr Lee's message
        self.assertIn(b"I'll submit by Friday.", drafts[0].raw)

    def test_unread_counts(self):
        counts = mail.unread_counts(self.accounts, factory=self.server.factory)
        self.assertEqual(list(counts.values()), [3])

    def test_wrong_password_is_a_clear_error_without_the_secret(self):
        bad = {1: mail.MailAccount(1, self.box.user, "imap.example.test", 993, "password", "wrong-secret")}
        with self.assertRaises(mail.MailError) as caught:
            mail.search(bad, factory=self.server.factory, today=NOW)
        self.assertIn("sign-in was refused", str(caught.exception))
        self.assertNotIn("wrong-secret", str(caught.exception))

    def test_a_server_refusal_mid_session_is_a_mail_error(self):
        self.box.fail = {"SEARCH"}
        with self.assertRaises(mail.MailError):
            self.search()


if __name__ == "__main__":
    unittest.main()
