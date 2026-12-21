"""Leak prevention and the lockdown protocol (iris/security/guard.py), on synthetic secrets only."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from iris.security import guard
from iris.security.guard import (LockdownActive, SecretLeakBlocked, child_environment, ensure_not_locked,
                                 guard_outgoing, incidents, is_secret_setting, leaked_settings, lockdown,
                                 lockdown_status, record_incident, register_settings, rotation_steps, unlock)

API_KEY = "sk-or-v1-0123456789abcdef0123456789abcdef"
APP_PASSWORD = "abcdefghijklmnop"
CAL_LINK = "https://calendar.google.com/calendar/ical/x%40example.com/private-0123456789abcdef0123456789abcdef/basic.ics"
SETTINGS = {
    "IRIS_API_KEY": API_KEY,
    "IRIS_MAIL_ACCOUNT_1": json.dumps({"address": "owner@gmail.com", "host": "imap.gmail.com", "secret": APP_PASSWORD}),
    "IRIS_CALENDAR_ICS_URL": CAL_LINK,
    "IRIS_MODEL": "nvidia/nemotron-3.5-lightning:free",
    "IRIS_TIMEZONE": "America/New_York",
}


class Isolated(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        saved_known = dict(guard._known)
        guard._known.clear()
        self.addCleanup(lambda: (guard._known.clear(), guard._known.update(saved_known)))
        patcher = patch.object(guard, "SECURITY_DIR", self.directory)
        patcher.start()
        self.addCleanup(patcher.stop)
        register_settings(SETTINGS)


class GuardTests(Isolated):
    def test_secret_settings_are_recognised(self):
        for name in ("IRIS_API_KEY", "IRIS_FISH_API_KEY", "IRIS_MAIL_ACCOUNT_2", "IRIS_CALENDAR_ICS_URL_3",
                     "TWILIO_AUTH_TOKEN", "IRIS_PROVIDER_GROQ_API_KEY"):
            self.assertTrue(is_secret_setting(name), name)
        for name in ("IRIS_MODEL", "IRIS_TIMEZONE", "IRIS_AUTO_REMINDER_SMS", "IRIS_OBSIDIAN_INDEX"):
            self.assertFalse(is_secret_setting(name), name)

    def test_outgoing_text_with_a_secret_is_blocked_and_recorded_without_the_secret(self):
        guard_outgoing("What's on tomorrow?", "the AI model")  # ordinary text passes
        for text, setting in ((f"my key is {API_KEY}", "IRIS_API_KEY"),
                              (f"password {APP_PASSWORD} for gmail", "IRIS_MAIL_ACCOUNT_1"),
                              ("link private-0123456789abcdef0123456789abcdef", "IRIS_CALENDAR_ICS_URL")):
            with self.subTest(setting=setting), self.assertRaises(SecretLeakBlocked) as caught:
                guard_outgoing(text, "the AI model")
            self.assertIn(setting, str(caught.exception))
        log = (self.directory / "incidents.jsonl").read_text(encoding="utf-8")
        self.assertEqual(log.count("blocked_outgoing_secret"), 3)
        for secret in (API_KEY, APP_PASSWORD, "0123456789abcdef0123456789abcdef"):
            self.assertNotIn(secret, log)

    def test_mail_address_alone_is_not_a_secret(self):
        self.assertEqual(leaked_settings("Email owner@gmail.com about the timetable"), [])

    def test_incidents_never_store_a_secret_even_if_asked_to(self):
        record_incident("test", detail=f"oops {API_KEY}")
        self.assertNotIn(API_KEY, (self.directory / "incidents.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(incidents()[-1]["note"], "details withheld: they contained a secret")

    def test_programs_iris_starts_get_no_secrets(self):
        base = {"PATH": "C:\\Windows", "IRIS_API_KEY": API_KEY, "IRIS_MODEL": "m",
                "SOMETHING": f"--token {API_KEY}", "IRIS_MAIL_ACCOUNT_1": "{}"}
        self.assertEqual(child_environment(base), {"PATH": "C:\\Windows", "IRIS_MODEL": "m"})

    def test_provider_request_is_blocked_before_sending(self):
        from iris.brain.llm import GenerationOptions, LLMMessage, LLMRequest, MessageRole
        from iris.brain.providers.openai_compatible import (OpenAICompatibleConfig, OpenAICompatibleError,
                                                            OpenAICompatibleProvider)
        provider = OpenAICompatibleProvider(OpenAICompatibleConfig("t", "http://127.0.0.1:9/v1", api_key="x"))
        request = LLMRequest(model="m", messages=(LLMMessage(MessageRole.USER, f"note: {API_KEY}"),),
                             options=GenerationOptions())
        with patch("iris.brain.providers.openai_compatible.urlopen") as sent, \
                self.assertRaises(OpenAICompatibleError) as caught:
            provider._generate(request)
        sent.assert_not_called()
        self.assertIn("Nothing was sent", str(caught.exception))
        self.assertNotIn(API_KEY, str(caught.exception))

    def test_email_draft_with_a_secret_is_refused_before_approval(self):
        from iris.mail import _prepare_draft
        with self.assertRaises(ValueError):
            _prepare_draft({"to": "a@b.example", "subject": "hi", "body": f"use {APP_PASSWORD}"})
        prepared, summary = _prepare_draft({"to": "a@b.example", "subject": "hi", "body": "See you Friday."})
        self.assertIn("will not be sent", summary)


class LockdownTests(Isolated):
    def setUp(self):
        super().setUp()
        self.config = dict(SETTINGS)
        self.storage = dict(read=lambda: dict(self.config), save=self.config.update,
                            protect=lambda data: b"sealed:" + data[::-1], unprotect=lambda data: data[7:][::-1],
                            path=self.directory)

    def test_lockdown_seals_secrets_stops_connections_and_unlock_restores(self):
        result = lockdown("Owner said: lock down", **self.storage)
        self.assertEqual(result["sealed"], ["IRIS_API_KEY", "IRIS_CALENDAR_ICS_URL", "IRIS_MAIL_ACCOUNT_1"])
        self.assertEqual({k: v for k, v in self.config.items() if v}, {"IRIS_MODEL": SETTINGS["IRIS_MODEL"],
                                                                    "IRIS_TIMEZONE": "America/New_York"})
        self.assertNotIn(API_KEY.encode(), (self.directory / "sealed.dpapi").read_bytes())  # stored protected
        self.assertTrue(lockdown_status(self.directory))
        with self.assertRaises(LockdownActive):
            ensure_not_locked("anything", path=self.directory)
        with self.assertRaises(LockdownActive):
            guard_outgoing("hello", "the AI model")
        self.assertEqual(len(result["rotate"]), 3)
        # Running it again (e.g. two triggers) keeps everything sealed.
        lockdown("second trigger", **self.storage)
        self.config["IRIS_API_KEY"] = "sk-or-v1-NEWKEYNEWKEYNEWKEYNEWKEY"  # owner rotated one key meanwhile
        restored = unlock(**self.storage)
        self.assertEqual(restored["restored"], ["IRIS_CALENDAR_ICS_URL", "IRIS_MAIL_ACCOUNT_1"])
        self.assertEqual(restored["kept_new"], ["IRIS_API_KEY"])
        self.assertEqual(self.config["IRIS_API_KEY"], "sk-or-v1-NEWKEYNEWKEYNEWKEYNEWKEY")
        self.assertEqual(self.config["IRIS_CALENDAR_ICS_URL"], CAL_LINK)
        self.assertIsNone(lockdown_status(self.directory))
        ensure_not_locked("anything", path=self.directory)
        kinds = [entry["kind"] for entry in incidents(self.directory)]
        self.assertEqual(kinds, ["lockdown", "lockdown", "unlocked"])

    def test_mail_and_calendar_refuse_to_connect_in_lockdown(self):
        lockdown("test", **self.storage)
        from iris.calendar_sync import CalendarSyncError, download
        from iris.mail import MailAccount, MailError, _connect
        with self.assertRaises(MailError):
            _connect(MailAccount(1, "o@gmail.com", "imap.gmail.com", secret="x" * 16),
                     factory=lambda host, port: self.fail("must not connect"))
        with self.assertRaises(CalendarSyncError):
            download(CAL_LINK, opener=object())

    def test_rotation_steps_name_each_kind_once(self):
        steps = rotation_steps(["IRIS_MAIL_ACCOUNT_1", "IRIS_MAIL_ACCOUNT_2", "IRIS_FISH_API_KEY", "IRIS_API_KEY"])
        self.assertEqual(len(steps), 3)
        self.assertTrue(any("apppasswords" in step for step in steps))

    def test_voice_command_locks_down(self):
        from iris.desktop.commands import DesktopCommands
        with patch("iris.security.guard.lockdown", return_value={"sealed": ["IRIS_API_KEY"], "rotate": ["x"]}) as run:
            reply = DesktopCommands.handle(object.__new__(DesktopCommands), "IRIS, lock down!")
        self.assertIn("Lockdown in effect", reply["reply"])
        self.assertIn("lock down", run.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
