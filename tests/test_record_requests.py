"""Remember, correct, forget and list requests in the owner's own words: done first, checked, then reported.

The model's answer is supplied here. Whether the real model understands untidy wording is checked live by
scripts/conversation_check.py.
"""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from iris.desktop import record_requests as r
from iris.desktop.runtime import DesktopRuntime
from iris.memory.store import MemoryStore
from tests import test_brain_engine as fixtures


class RecordRequestTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        brain, self.fast, _ = fixtures.BrainEngineTests().make_brain()
        self.app = DesktopRuntime(settings={"IRIS_MODEL": "synthetic", "IRIS_PROVIDER_URL": "http://127.0.0.1:9",
                                            "IRIS_AUTO_ORGANIZE_ENABLED": "true"}, data_dir=self.folder, brain=brain)
        self.addCleanup(self.app.close)
        self.app.autonomy.submit = lambda *a, **k: None  # the background organiser has its own tests
        self.seen, self.prompts, self.yes = [], [], True

    def say(self, text, *actions, rest=""):
        def ask(data):
            self.seen.append(data)
            return {"actions": [a(data) if callable(a) else a for a in actions], "rest": rest}
        self.app._record_ask = ask
        self.prompts.clear()
        with patch.object(self.app, "approve", side_effect=lambda s, *a, **k: (self.prompts.append(s), self.yes)[1]):
            return self.app.chat(text)["reply"]

    def facts(self):
        with MemoryStore(self.app.memory_path) as store:
            return [m.summary for m in store.current()]

    def remember(self, quote="i study best on the third floor"):
        return self.say("remember that " + quote, {"do": "remember", "quote": quote, "about": "study place"})

    def first(self, kind, **extra):
        return lambda data: {"do": kind, "id": data["MEMORIES" if kind in ("forget", "correct") else "TASKS"][0]["id"], **extra}

    def test_remember_is_stored_before_the_reply(self):
        self.assertIn("I'll remember that", self.remember())
        self.assertEqual(self.facts(), ["i study best on the third floor"])
        self.assertEqual(self.prompts, [])
        self.assertIn("already have that", self.remember())
        self.assertEqual(len(self.facts()), 1)

    def test_a_kept_fact_reaches_the_model_in_every_kind_of_talk(self):
        from iris.memory.context import build_context
        self.remember()
        with MemoryStore(self.app.memory_path) as store:
            for mode in ("normal", "operations", "companion", "council"):
                self.assertIn("third floor", build_context(store, "where do i study best", mode).text, mode)

    def test_correction_replaces_the_old_fact_and_can_be_undone(self):
        self.remember()
        reply = self.say("actually that's not true anymore, i study at the cafe now",
                         self.first("correct", quote="i study at the cafe now", about="study place"))
        self.assertIn("Updated", reply)
        self.assertEqual(self.facts(), ["i study at the cafe now"])
        self.app.autonomy.organizer.undo(self.app.autonomy.organizer.activity()[0]["id"])
        self.assertEqual(self.facts(), ["i study best on the third floor"])

    def test_forgetting_asks_and_leaves_no_copy_anywhere(self):
        self.remember("i study at the zanzibar cafe")
        self.say("that's outdated, it is the quokka library now", self.first("correct", quote="it is the quokka library now", about="study place"))
        self.yes = False
        self.assertIn("kept it", self.say("forget where i study", self.first("forget")))
        self.assertEqual(len(self.facts()), 1)
        self.yes = True
        self.assertEqual(self.say("forget where i study", self.first("forget")), "Forgotten, sir.")
        self.assertIn("quokka", self.prompts[0])
        self.assertEqual((self.facts(), self.app.history), ([], []))
        self.assertEqual([a for a in self.app.autonomy.organizer.activity() if a["kind"] == "memory"], [])
        for file in self.folder.glob("*.sqlite3"):
            with closing(sqlite3.connect(file)) as db:
                text = "\n".join(db.iterdump()).lower()
            self.assertNotIn("quokka", text, file.name)
            self.assertNotIn("zanzibar", text, file.name)  # the version it replaced goes too

    def test_memories_panel_forgets_as_completely(self):
        self.remember("my bike is called quokka")
        with patch.object(self.app, "approve", return_value=True), MemoryStore(self.app.memory_path) as store:
            identifier = store.current()[0].id
            self.app.forget_memory(identifier)
        self.assertEqual(self.app.history, [])
        for file in self.folder.glob("*.sqlite3"):
            with closing(sqlite3.connect(file)) as db:
                self.assertNotIn("quokka", "\n".join(db.iterdump()).lower(), file.name)

    def test_approval_names_outside_text_read_just_before(self):
        from iris.tools.outside_text import OutsideText
        from types import SimpleNamespace
        self.remember()
        outside = OutsideText()
        outside.read("your calendar")
        with patch.object(self.app.brain, "_tool_executor", SimpleNamespace(outside=outside), create=True):
            self.app.brain._tool_executor.specifications = lambda: ()
            self.say("forget where i study", self.first("forget"))
        self.assertIn("I recently read your calendar", self.prompts[0])

    def test_nothing_to_forget_is_said_plainly(self):
        self.assertIn("nothing saved about that", self.say("forget what i said about my boat", {"do": "forget", "id": ""}))
        self.assertEqual(self.prompts, [])

    def test_list_add_follow_up_and_tick_off(self):
        text = "i need to hand in my lab report tuesday, put that on my list"
        reply = self.say(text, {"do": "add_task", "quote": "i need to hand in my lab report tuesday", "title": "hand in my lab report", "deadline": "tuesday"})
        self.assertRegex(reply, r"On your list, sir: hand in my lab report, due Tuesday \d+ \w+$")
        self.assertEqual([t["title"] for t in self.app.tasks() if t["status"] == "open"], ["hand in my lab report"])
        self.assertIn("lab report", self.seen[0]["CURRENT"])
        reply = self.say("cool i handed it in already so tick it off", self.first("finish_task"))
        self.assertIn("ticked off: hand in my lab report", reply)
        self.assertTrue(any("lab report" in row["said"] for row in self.seen[-1]["EARLIER"]))
        self.assertEqual([t["status"] for t in self.app.tasks()], ["completed"])
        self.assertEqual(self.prompts, [])

    def test_removing_or_an_unclear_task_asks_first(self):
        self.say("put water the cactus on my list", {"do": "add_task", "quote": "water the cactus", "title": "water the cactus", "deadline": ""})
        self.app.reset()
        self.yes = False
        self.assertIn("left it on your list", self.say("take the cactus one off my list", self.first("remove_task")))
        self.app.reset()  # nothing said lately names it
        self.assertIn("left it on your list", self.say("i already did that other thing", self.first("finish_task")))
        self.assertEqual(len(self.prompts), 1)
        self.assertEqual([t["status"] for t in self.app.tasks()], ["open"])

    def test_invented_words_ids_and_tentative_statements_change_nothing(self):
        for action in ({"do": "remember", "quote": "i love jazz", "about": "music"}, {"do": "correct", "id": "nope", "quote": ""},
                       {"do": "finish_task", "id": "nope"}, {"do": "add_task", "quote": "buy a boat", "title": "buy a boat"},
                       {"do": "send_email", "quote": "remember this"}, "text", {"do": "add_task", "quote": "my list", "title": "invented words here"}):
            with self.subTest(action=action):
                self.say("remember this is for my list", action)
                self.assertEqual((self.facts(), self.app.tasks(), self.prompts), ([], [], []))
        self.say("maybe remember i might move to oslo if i get in", {"do": "remember", "quote": "i might move to oslo if i get in", "about": "home"})
        self.say("don't put buy milk on my list", {"do": "add_task", "quote": "buy milk", "title": "buy milk"})
        self.assertEqual((self.facts(), self.app.tasks()), ([], []))

    def test_sensitive_facts_need_a_yes_and_secrets_are_never_kept(self):
        self.yes = False
        self.assertIn("haven't saved", self.say("remember that my diagnosis is asthma", {"do": "remember", "quote": "my diagnosis is asthma", "about": "health"}))
        self.assertEqual(len(self.prompts), 1)
        self.say("remember my password is hunter2swordfish", {"do": "remember", "quote": "my password is hunter2swordfish", "about": "login"})
        self.assertEqual(self.facts(), [])

    def test_with_automatic_organising_off_every_change_asks(self):
        brain, _, _ = fixtures.BrainEngineTests().make_brain()
        other = DesktopRuntime(settings={"IRIS_MODEL": "synthetic", "IRIS_PROVIDER_URL": "http://127.0.0.1:9", "IRIS_AUTO_ORGANIZE_ENABLED": "false"},
                               data_dir=self.folder / "off", brain=brain)
        self.addCleanup(other.close)
        self.app, self.yes = other, False
        self.assertIn("haven't saved", self.remember())
        self.assertIn("haven't added", self.say("put eggs on my list", {"do": "add_task", "quote": "eggs", "title": "eggs"}))
        self.assertEqual((self.facts(), other.tasks()), ([], []))
        self.yes = True
        self.assertIn("On your list", self.say("put eggs on my list", {"do": "add_task", "quote": "eggs", "title": "eggs"}))
        self.assertEqual(len(self.prompts), 1)

    def test_ordinary_messages_cost_nothing(self):
        for text in ("what is compound interest?", "do you remember where i study?", "remind me to call mum at 5", "remember to buy milk",
                     "explain further", "/remember x", "don't let me forget to eat"):
            self.assertFalse(r.may_ask(text), text)
        for text in ("remember i like tea", "forget that", "that's no longer true", "can you put eggs on my list?", "i've already sent the form",
                     "tick off the dentist", "scrap what i told you about jo"):
            self.assertTrue(r.may_ask(text), text)

    def test_model_away_still_remembers_a_plain_request(self):
        def away(data):
            raise OSError("synthetic")
        self.app._record_ask = away
        self.assertIn("I'll remember", self.app.chat("Remember that my bus is the 24.")["reply"])
        self.assertEqual(self.facts(), ["my bus is the 24"])

    def test_notes_are_approved_written_and_read_back(self):
        book = self.app.autonomy.notebook
        text = "make a note in obsidian that the kiln needs a new element"
        new = {"do": "save_note", "quote": "the kiln needs a new element", "title": "Kiln repairs"}
        self.yes = False
        self.assertIn("haven't saved", self.say(text, new))
        self.assertEqual(book.search("kiln"), [])
        self.yes = True
        reply = self.say(text, new)
        self.assertIn("Kiln repairs\n\nthe kiln needs a new element", self.prompts[0])
        path = book.root / reply.split("\n")[1]
        self.assertIn("the kiln needs a new element", path.read_text(encoding="utf-8"))
        path.write_text("Owner's own line.\n\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
        reply = self.say("add the shop opens at nine to my kiln note", {"do": "add_to_note", "quote": "the shop opens at nine", "name": "kiln note"})
        self.assertIn("read the file back", reply)
        self.say("add bring gloves to that note", {"do": "add_to_note", "quote": "bring gloves", "name": path.name})
        saved = path.read_text(encoding="utf-8")
        for words in ("Owner's own line.", "the kiln needs a new element", "the shop opens at nine", "bring gloves"):
            self.assertIn(words, saved)
        self.assertIn("couldn't find", self.say("add eggs to my boat note", {"do": "add_to_note", "quote": "eggs", "name": "boat note"}))

        def meddle(summary, *a, **k):
            path.write_text("Changed meanwhile.", encoding="utf-8")
            return True
        with patch.object(self.app, "approve", side_effect=meddle):
            self.app._record_ask = lambda data: {"actions": [{"do": "add_to_note", "quote": "gas bill", "name": "kiln"}]}
            self.assertIn("changed while I was asking", self.app.chat("add gas bill to my kiln note")["reply"])
        self.assertEqual(path.read_text(encoding="utf-8"), "Changed meanwhile.")

    def test_the_other_half_of_a_message_is_still_answered(self):
        reply = self.say("remember i like tea. how far is the moon?", {"do": "remember", "quote": "i like tea", "about": "drinks"},
                         rest="how far is the moon?")
        self.assertTrue(reply.startswith("I'll remember that, sir: i like tea\n\n"), reply)
        self.assertEqual(len(self.fast.requests), 1)
        self.assertEqual(self.fast.requests[0].messages[-1].content, "how far is the moon?")


if __name__ == "__main__":
    unittest.main()
