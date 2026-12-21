"""Email over IMAP against a fake server: read-only searching and reading, approved drafts only."""
from datetime import datetime, timezone
from email.message import EmailMessage
import json
import re
import unittest

from iris.brain.engine import DRAFT_REQUEST, IRISBrain
from iris.brain.llm import LLMRegistry, ModelTarget
from iris.brain.model_policy import CouncilPlan, CouncilSeat, ModelPolicy
from iris.identity import load_identity
from iris.mail import (MAIL_PERMISSIONS, MailAccount, MailError, configured_accounts, is_mail_request, read,
                       redact, register_mail, save_draft, search, setting_name, unread_counts)
from iris.terminal import load_config
from iris.tools import ToolExecutor, ToolRegistry
from tests.test_agent_loop import ScriptedProvider, answer

NOW = datetime(2026, 12, 20, 17, tzinfo=timezone.utc)
PERSONAL = MailAccount(1, "owner@gmail.com", "imap.gmail.com", secret="abcdabcdabcdabcd")
SCHOOL = MailAccount(2, "owner@school.example", "imap.school.example", secret="efghefghefghefgh")


def message(uid, sender, subject, body, *, date="Fri, 18 Dec 2026 15:04:00 -0500", html=False, attachment=False):
    item = EmailMessage()
    item["From"], item["To"], item["Subject"], item["Date"] = sender, "owner@gmail.com", subject, date
    item["Message-ID"] = f"<m{uid}@example.com>"
    if html:
        item.set_content("<html><body><p>Hello</p><script>evil()</script><p>" + body + "</p></body></html>",
                         subtype="html")
    else:
        item.set_content(body)
    if attachment:
        item.add_attachment(b"%PDF-1.4", maintype="application", subtype="pdf", filename="syllabus.pdf")
    return item.as_bytes()


class FakeIMAP:
    """Enough of imaplib.IMAP4 for IRIS; records every command so tests can check nothing changes."""

    def __init__(self, messages, *, password, folders=(b'(\\HasNoChildren) "/" "INBOX"',
                                                   b'(\\HasNoChildren \\Drafts) "/" "[Gmail]/Drafts"')):
        self.messages, self.password, self.folders = messages, password, list(folders)
        self.commands, self.appended, self.readonly = [], [], None

    def login(self, user, password):
        self.commands.append("LOGIN")
        if password != self.password:
            import imaplib
            raise imaplib.IMAP4.error("AUTHENTICATIONFAILED")
        return "OK", [b"ok"]

    def select(self, mailbox, readonly=False):
        self.commands.append(f"SELECT {mailbox} readonly={readonly}")
        self.readonly = readonly
        return "OK", [str(len(self.messages)).encode()]

    def uid(self, command, *args):
        self.commands.append(f"UID {command} {' '.join(map(str, args))}")
        if command == "SEARCH":
            text = " ".join(map(str, args)).lower()
            wanted = [uid for uid, (flags, raw) in sorted(self.messages.items())
                      if not ("from" in text and "prof" in text) or b"prof" in raw.lower()]
            if "is:unread" in text or "unseen" in text:
                wanted = [uid for uid in wanted if "\\Seen" not in self.messages[uid][0]]
            return "OK", [" ".join(map(str, wanted)).encode()]
        if command == "FETCH":
            assert "PEEK" in args[1], "IRIS must never fetch in a way that marks mail read"
            data = []
            for uid in str(args[0]).split(","):
                flags, raw = self.messages[int(uid)]
                if "HEADER.FIELDS" in args[1]:
                    raw = raw.split(b"\n\n", 1)[0] + b"\n\n"
                data += [(f"{uid} (UID {uid} FLAGS ({flags}) BODY[] {{{len(raw)}}}".encode(), raw), b")"]
            return "OK", data
        raise AssertionError(f"unexpected UID {command}")

    def list(self):
        return "OK", self.folders

    def append(self, mailbox, flags, date_time, raw):
        self.commands.append(f"APPEND {mailbox} {flags}")
        self.appended.append((mailbox, flags, raw))
        return "OK", [b"APPEND completed"]

    def status(self, mailbox, names):
        unseen = sum("\\Seen" not in flags for flags, _ in self.messages.values())
        return "OK", [f'"INBOX" (UNSEEN {unseen})'.encode()]

    def logout(self):
        self.commands.append("LOGOUT")


class MailTests(unittest.TestCase):
    def setUp(self):
        self.servers = {
            "imap.gmail.com": FakeIMAP({
                101: ("\\Seen", message(101, "Dr Lee <prof.lee@school.example>", "Re: Assignment 3 extension",
                                         "Yes, Friday is fine. password: hunter2hunter2")),
                102: ("", message(102, "Jobs <alerts@jobs.example>", "5 new internships",
                                  "Junior developer roles", date="Sat, 19 Dec 2026 09:00:00 -0500", html=True)),
            }, password=PERSONAL.secret),
            "imap.school.example": FakeIMAP({
                7: ("", message(7, "Registrar <reg@school.example>", "Winter timetable", "Classes start 11 Jan",
                                date="Sun, 20 Dec 2026 08:00:00 -0500", attachment=True)),
            }, password=SCHOOL.secret, folders=(b'(\\HasNoChildren) "." "INBOX"', b'(\\HasNoChildren) "." "Drafts"')),
        }
        self.accounts = {1: PERSONAL, 2: SCHOOL}

    def factory(self, host, port):
        return self.servers[host]

    def test_search_merges_accounts_newest_first_and_never_changes_mail(self):
        result = search(self.accounts, factory=self.factory, today=NOW)
        self.assertEqual([m["subject"] for m in result["messages"]],
                         ["Winter timetable", "5 new internships", "Re: Assignment 3 extension"])
        self.assertEqual(result["messages"][0]["id"], "2:7")
        self.assertTrue(result["messages"][1]["unread"])
        self.assertEqual(result["messages"][1]["snippet"], "Hello\nJunior developer roles")  # HTML, no script
        self.assertIn("[hidden: looks like a password or key]", result["messages"][2]["snippet"])
        for server in self.servers.values():
            self.assertTrue(server.readonly)
            self.assertFalse(any(c.startswith(("UID STORE", "APPEND", "EXPUNGE")) for c in server.commands))
            self.assertEqual(server.commands[-1], "LOGOUT")

    def test_gmail_uses_its_own_search_terms(self):
        search(self.accounts, account=1, query="from:prof", unread_only=True, days=30, factory=self.factory, today=NOW)
        command = next(c for c in self.servers["imap.gmail.com"].commands if c.startswith("UID SEARCH"))
        self.assertEqual(command, 'UID SEARCH X-GM-RAW "from:prof newer_than:30d is:unread"')
        search(self.accounts, account=2, query="timetable", factory=self.factory, today=NOW)
        command = next(c for c in self.servers["imap.school.example"].commands if c.startswith("UID SEARCH"))
        self.assertEqual(command, 'UID SEARCH SINCE 06-Dec-2026 TEXT "timetable"')

    def test_one_failing_account_is_reported_and_the_others_still_answer(self):
        self.servers["imap.school.example"].password = "changed"
        result = search(self.accounts, factory=self.factory, today=NOW)
        self.assertEqual(len(result["messages"]), 2)
        self.assertIn("account 2 (owner@school.example): sign-in was refused", result["problems"][0])
        self.assertNotIn(SCHOOL.secret, json.dumps(result))

    def test_read_gives_body_and_attachment_names_without_marking_read(self):
        result = read(self.accounts, id="2:7", factory=self.factory)
        self.assertEqual((result["subject"], result["body"], result["attachments"]),
                         ("Winter timetable", "Classes start 11 Jan", ["syllabus.pdf"]))
        self.assertEqual(result["date"], "Sunday 20 December 2026, 8:00")
        with self.assertRaises(ValueError):
            read(self.accounts, id="7")

    def test_draft_is_saved_threaded_and_never_sent(self):
        result = save_draft(self.accounts, to="prof.lee@school.example", subject="Re: Assignment 3 extension",
                            body="Thank you, I will submit on Friday.", reply_to_sender="prof.lee@school.example",
                            factory=self.factory)
        self.assertEqual((result["saved"], result["sent"], result["folder"], result["threaded_reply"]),
                         (True, False, "[Gmail]/Drafts", True))
        mailbox, flags, raw = self.servers["imap.gmail.com"].appended[0]
        self.assertEqual((mailbox, flags), ('"[Gmail]/Drafts"', "(\\Draft)"))
        self.assertIn(b"In-Reply-To: <m101@example.com>", raw)
        self.assertIn(b"From: owner@gmail.com", raw)
        school = save_draft(self.accounts, account=2, to="reg@school.example", subject="Timetable",
                            body="Thanks.", factory=self.factory)
        self.assertEqual(school["folder"], "Drafts")

    def test_draft_refuses_header_injection_and_bad_addresses(self):
        for to in ("not an address", "a@b.example\r\nBcc: x@y.example"):
            with self.subTest(to=to), self.assertRaises(ValueError):
                save_draft(self.accounts, to=to, subject="Hi", body="Hi", factory=self.factory)
        self.assertEqual(self.servers["imap.gmail.com"].appended, [])

    def test_unread_counts_per_account(self):
        self.assertEqual(unread_counts(self.accounts, factory=self.factory),
                         {PERSONAL.label: 1, SCHOOL.label: 1})

    def test_bad_sign_in_message_never_contains_the_secret(self):
        self.servers["imap.gmail.com"].password = "other"
        with self.assertRaises(MailError) as caught:
            search(self.accounts, account=1, factory=self.factory, today=NOW)
        self.assertNotIn(PERSONAL.secret, str(caught.exception))
        self.assertNotIn(PERSONAL.secret, repr(PERSONAL))


class SettingsTests(unittest.TestCase):
    def test_numbered_accounts_from_settings(self):
        value = json.dumps({"address": "owner@gmail.com", "host": "imap.gmail.com", "auth": "password",
                            "secret": "abcd"})
        env = {setting_name(1): value, setting_name(3): value.replace("owner@", "work@"),
               setting_name(2): "not json", setting_name(4): json.dumps({"address": "x@y.z", "host": "h",
                                                                         "auth": "oauth", "secret": "s"})}
        self.assertEqual(sorted(configured_accounts(env)), [1, 3])
        with self.assertRaises(ValueError):
            setting_name(6)

    def test_accounts_reach_the_config_and_register_tools(self):
        value = json.dumps({"address": "owner@gmail.com", "host": "imap.gmail.com", "secret": "abcd"})
        config = load_config({"IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_MODEL": "m", setting_name(1): value})
        self.assertEqual([a.address for a in config.mail_accounts], ["owner@gmail.com"])
        self.assertNotIn("abcd", repr(config))
        registry = register_mail(ToolRegistry(), {1: config.mail_accounts[0]}, "America/Toronto")
        specs = {spec.name: spec for spec in registry.specifications()}
        self.assertEqual(set(specs), {"mail_search", "mail_read", "mail_draft"})
        self.assertEqual(specs["mail_draft"].authority, "YELLOW")
        self.assertTrue(specs["mail_draft"].side_effects)
        self.assertIn("owner@gmail.com", specs["mail_search"].description)

    def test_redaction_and_request_words(self):
        self.assertEqual(redact("api_key=sk-abcdefghijklmnop"), "[hidden: looks like a password or key]")
        self.assertTrue(is_mail_request("Did my professor reply?"))
        self.assertTrue(is_mail_request("Any new emails?"))
        self.assertFalse(is_mail_request("What's on tomorrow?"))
        self.assertIsNone(DRAFT_REQUEST.search("Did my professor reply?"))
        self.assertIsNotNone(DRAFT_REQUEST.search("Reply to Dr Lee saying Friday works"))


class EngineTests(unittest.TestCase):
    def brain(self):
        provider = ScriptedProvider([answer("Done.")])
        registry = LLMRegistry()
        registry.register(provider)
        target = ModelTarget("fake", "fake-model")
        policy = ModelPolicy(fast=target, deep=target, council=CouncilPlan(
            seats=(CouncilSeat("a", "One view.", target), CouncilSeat("b", "Another view.", target)), chairman=target))
        brain = IRISBrain(identity=load_identity(), model_policy=policy, llm_registry=registry,
                          tool_executor=ToolExecutor(register_mail(ToolRegistry(), {1: PERSONAL}, "America/Toronto")),
                          tool_permissions=MAIL_PERMISSIONS)
        return brain, provider

    def offered(self, provider):
        return {tool.name for tool in (provider.requests[0].tools or ())}

    def test_reads_are_always_offered_drafts_only_for_email_requests(self):
        brain, provider = self.brain()
        brain.respond("What should I focus on today?")
        self.assertEqual(self.offered(provider), {"mail_search", "mail_read"})
        brain, provider = self.brain()
        brain.respond("Did my professor reply?")
        self.assertEqual(self.offered(provider), {"mail_search", "mail_read", "mail_draft"})

    def test_a_draft_order_offers_only_the_draft_first(self):
        brain, provider = self.brain()
        brain.respond("Reply to Dr Lee saying Friday works for me")
        self.assertEqual(self.offered(provider), {"mail_draft"})


if __name__ == "__main__":
    unittest.main()
