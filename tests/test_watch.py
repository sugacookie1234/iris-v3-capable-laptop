"""Watchtower v1 (iris/watch.py): one real new update, no duplicates, quiet hours. No network."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from iris.brain.engine import IRISBrain
from iris.brain.llm import LLMRegistry, ModelTarget
from iris.brain.model_policy import CouncilPlan, CouncilSeat, ModelPolicy
from iris.identity import load_identity
from iris.mail import MAIL_PERMISSIONS, MailAccount, register_mail
from iris.security import guard
from iris.tools import ToolExecutor, ToolRegistry
from iris.watch import (WATCH_PERMISSIONS, WatchStore, check_once, in_quiet_hours, is_watch_request,
                        register_watch)
from tests.test_agent_loop import ScriptedProvider, answer

ACCOUNTS = {1: MailAccount(1, "owner@gmail.com", "imap.gmail.com", secret="abcdabcdabcdabcd")}
NOON = datetime(2026, 12, 21, 17, 0, tzinfo=timezone.utc)      # 12:00 in Toronto
NIGHT = datetime(2026, 12, 22, 5, 30, tzinfo=timezone.utc)     # 00:30 in Toronto


class Inbox:
    """Stands in for iris.mail.search; records the searches IRIS makes."""

    def __init__(self, *messages):
        self.messages, self.searches = list(messages), []

    def add(self, uid, sender="Dr Lee <lee@school.example>", subject="Re: extension"):
        self.messages.append({"id": f"1:{uid}", "from": sender, "subject": subject, "date": "Monday 21 December 2026, 12:00"})

    def __call__(self, accounts, **arguments):
        self.searches.append(arguments)
        return {"messages": list(self.messages)}


class WatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = WatchStore(Path(self.tmp.name) / "monitors.sqlite3")
        patcher = patch.object(guard, "SECURITY_DIR", Path(self.tmp.name) / "security")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.alerts = []

    def check(self, inbox, now=NOON, store=None):
        return check_once(store or self.store, ACCOUNTS, search=inbox, now=now,
                          alert=lambda kind, summary: self.alerts.append((kind, summary)))

    def test_old_mail_never_alerts_and_a_new_reply_alerts_exactly_once(self):
        watch = self.store.create(sender="Dr Lee", now=NOON)
        inbox = Inbox()
        inbox.add(100, subject="Old thread")
        self.assertEqual(self.check(inbox), [])                       # baseline: already there
        self.assertEqual(inbox.searches[0]["sender"], "Dr Lee")
        inbox.add(101)
        delivered = self.check(inbox)
        self.assertEqual([d["message"] for d in delivered], ["1:101"])
        self.assertEqual(self.alerts, [("call", "Dr Lee <lee@school.example> emailed: Re: extension "
                                                "(Monday 21 December 2026, 12:00).")])
        self.assertEqual(self.check(inbox), [])                       # stopped after the first match
        self.assertFalse(self.store.list()["watches"][0]["active"])
        self.assertEqual(watch["alert"], "call")

    def test_keep_going_never_repeats_even_after_a_restart(self):
        self.store.create(sender="lee@school.example", keep_going=True, now=NOON)
        inbox = Inbox()
        self.check(inbox)
        inbox.add(1)
        inbox.add(2)
        self.assertEqual(len(self.check(inbox)), 2)
        reopened = WatchStore(self.store.path)                        # IRIS restarted
        self.assertEqual(self.check(inbox, store=reopened), [])
        inbox.add(3)
        self.assertEqual(len(self.check(inbox, store=reopened)), 1)
        self.assertEqual(len(self.alerts), 3)

    def test_quiet_hours_turn_a_call_into_a_notice(self):
        self.store.create(sender="Dr Lee", now=NOON)
        inbox = Inbox()
        self.check(inbox, now=NIGHT)
        inbox.add(5)
        self.check(inbox, now=NIGHT)
        self.assertEqual(self.alerts[0][0], "notice")
        self.assertTrue(in_quiet_hours(datetime(2026, 1, 1, 23, 30)))
        self.assertFalse(in_quiet_hours(datetime(2026, 1, 1, 7, 0)))

    def test_lockdown_stops_watching(self):
        self.store.create(sender="Dr Lee", now=NOON)
        (Path(self.tmp.name) / "security").mkdir()
        (Path(self.tmp.name) / "security" / "LOCKDOWN.json").write_text("{}", encoding="utf-8")
        inbox = Inbox()
        self.assertEqual(self.check(inbox), [])
        self.assertEqual(inbox.searches, [])

    def test_expiry_limits_and_validation(self):
        self.store.create(sender="Dr Lee", now=NOON - timedelta(days=31))
        self.assertEqual(self.store.active(NOON), [])
        for bad in ({"sender": ""}, {"sender": 'a"b'}, {"sender": "x", "alert": "sms"}):
            with self.assertRaises(ValueError):
                self.store.create(**bad)

    def test_unread_events_for_whats_new(self):
        self.store.create(sender="Dr Lee", now=NOON)
        inbox = Inbox()
        self.check(inbox)
        inbox.add(7)
        self.check(inbox)
        self.assertEqual(len(self.store.unread_events(mark_read=True)), 1)
        self.assertEqual(self.store.unread_events(), [])


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def brain(self):
        provider = ScriptedProvider([answer("Done.")])
        registry = LLMRegistry()
        registry.register(provider)
        target = ModelTarget("fake", "fake-model")
        policy = ModelPolicy(fast=target, deep=target, council=CouncilPlan(
            seats=(CouncilSeat("a", "One view.", target), CouncilSeat("b", "Another view.", target)), chairman=target))
        tools = register_watch(register_mail(ToolRegistry(), ACCOUNTS, "America/Toronto"),
                               Path(self.tmp.name) / "monitors.sqlite3")
        return IRISBrain(identity=load_identity(), model_policy=policy, llm_registry=registry,
                         tool_executor=ToolExecutor(tools),
                         tool_permissions=MAIL_PERMISSIONS | WATCH_PERMISSIONS), provider

    def test_a_watch_order_offers_only_watch_create_first(self):
        brain, provider = self.brain()
        brain.respond("Watch for a reply from Dr Lee and call me when it comes")
        self.assertEqual({t.name for t in provider.requests[0].tools}, {"watch_create"})

    def test_watch_tools_need_a_watch_request(self):
        brain, provider = self.brain()
        brain.respond("Good morning, IRIS.")
        self.assertNotIn("watch_create", {t.name for t in (provider.requests[0].tools or ())})
        self.assertTrue(is_watch_request("Let me know when my professor replies"))
        self.assertFalse(is_watch_request("Don't watch anything"))

    def test_watch_handlers_can_run_in_a_tool_process(self):
        import pickle
        registry = register_watch(ToolRegistry(), Path(self.tmp.name) / "monitors.sqlite3")
        for spec in registry.specifications():
            pickle.dumps(registry._resolve(spec.name)[1])


if __name__ == "__main__":
    unittest.main()
