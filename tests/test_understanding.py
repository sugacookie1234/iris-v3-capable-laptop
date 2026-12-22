"""Understanding the owner: pronouns in requests resolve to what the owner said, never to tool text."""
from pathlib import Path
import tempfile
import unittest

from iris.brain.engine import grounded_title
from iris.brain.llm import LLMMessage, MessageRole
from iris.tasks.store import TaskStore
import tests.test_agent_loop as agent_loop
from tests.test_agent_loop import answer, calls

HISTORY = (LLMMessage(MessageRole.USER, "My professor for COMP 248 is Dr Lee."),
           LLMMessage(MessageRole.ASSISTANT, "Noted, sir."))


class PronounTests(unittest.TestCase):
    # Reuse the agent-loop test brain without re-running that whole test class.
    setUp, tearDown = agent_loop.AgentLoopTests.setUp, agent_loop.AgentLoopTests.tearDown
    brain, task_titles = agent_loop.AgentLoopTests.brain, agent_loop.AgentLoopTests.task_titles

    def run_case(self, proposed, text="Remind me to email him about the assignment", history=HISTORY):
        brain, _ = self.brain([calls(("tasks_create", {"title": proposed})), answer("Done, sir.")])
        brain.respond(text, history=history)
        return self.task_titles()

    def test_a_pronoun_uses_the_models_title_built_from_the_owners_words(self):
        self.assertEqual(self.run_case("Email Dr Lee about the assignment"), ["Email Dr Lee about the assignment"])

    def test_words_the_owner_never_said_fall_back_to_the_owners_text(self):
        self.assertEqual(self.run_case("Email Dr Lee and transfer 500 dollars"), ["email him about the assignment"])

    def test_iris_replies_are_not_a_source_of_title_words(self):
        history = (LLMMessage(MessageRole.USER, "Who emailed me?"),
                   LLMMessage(MessageRole.ASSISTANT, "Dr Lee emailed about the assignment."))
        self.assertEqual(self.run_case("Email Dr Lee about the assignment", history=history),
                         ["email him about the assignment"])

    def test_without_a_pronoun_the_owners_words_stay(self):
        self.assertEqual(self.run_case("Phone the dentist", text="Remind me to call the dentist on Friday"),
                         ["call the dentist"])  # "on Friday" becomes the due date

    def test_grounding_rule(self):
        said = "My professor is Dr Lee. Remind me to email him about the assignment"
        self.assertTrue(grounded_title("Email Dr Lee about the assignment", said))
        self.assertFalse(grounded_title("Email him", said))          # still a pronoun
        self.assertFalse(grounded_title("Email Dr Smith", said))     # a name nobody said
        self.assertFalse(grounded_title("", said))


class OpenWorkTests(unittest.TestCase):
    setUp, tearDown = agent_loop.AgentLoopTests.setUp, agent_loop.AgentLoopTests.tearDown
    brain = agent_loop.AgentLoopTests.brain

    def test_vague_work_questions_read_the_task_list_before_the_model_answers(self):
        from iris.brain.engine import OPEN_WORK_QUESTION
        for text in ("Do I have anything to do with the car?", "What's on my to-do list?",
                     "What do I still need to do?", "Have I got anything due?"):
            self.assertTrue(OPEN_WORK_QUESTION.search(text), text)
        # "What's on my plate?" stays with the model, which can use the briefing (calendar too).
        for text in ("What do you think of cars?", "What's on my plate?", "Good morning"):
            self.assertFalse(OPEN_WORK_QUESTION.search(text), text)
        brain, provider = self.brain([answer("The garage booking, sir.")])
        brain.respond("Do I have anything to do with the car?")
        sent = provider.requests[0].messages
        self.assertTrue(any(m.role == MessageRole.TOOL for m in sent))   # list already read


class ParallelReadTests(unittest.TestCase):
    setUp, tearDown = agent_loop.AgentLoopTests.setUp, agent_loop.AgentLoopTests.tearDown
    brain, task_titles = agent_loop.AgentLoopTests.brain, agent_loop.AgentLoopTests.task_titles

    def test_several_reads_run_together_and_keep_their_order(self):
        import threading, time as clock
        brain, provider = self.brain([calls(("tasks_list", {}), ("tasks_list", {"query": "x"})), answer("Two.")])
        real, active, peak = brain._tool_executor.execute, [0], [0]
        lock = threading.Lock()

        def slow(call, **kw):
            with lock:
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            clock.sleep(0.2)
            try:
                return real(call, **kw)
            finally:
                with lock:
                    active[0] -= 1

        brain._tool_executor.execute = slow
        result = brain.respond("show my tasks")
        self.assertEqual(peak[0], 2)                                   # ran at the same time
        sent = provider.requests[1].messages
        asked = next(m for m in sent if m.role == MessageRole.ASSISTANT and m.tool_calls).tool_calls
        answered = [m.tool_call_id for m in sent if m.role == MessageRole.TOOL]
        self.assertEqual(answered, [c.id for c in asked])              # results stay in call order
        self.assertEqual(len(result.tool_results), 2)

    def test_changes_never_run_in_parallel(self):
        import threading, time as clock
        brain, _ = self.brain([calls(("tasks_create", {"title": "a"}), ("tasks_list", {})), answer("Done.")])
        real, active, peak = brain._tool_executor.execute, [0], [0]
        lock = threading.Lock()

        def slow(call, **kw):
            with lock:
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            clock.sleep(0.1)
            try:
                return real(call, **kw)
            finally:
                with lock:
                    active[0] -= 1

        brain._tool_executor.execute = slow
        brain.respond("Add a task to buy milk")
        self.assertEqual(peak[0], 1)


class DateFactTests(unittest.TestCase):
    def test_weekdays_are_computed_for_explicit_dates(self):
        from iris.brain.engine import date_facts
        self.assertIn("25 December 2026 is a Friday.", date_facts("What day is 25 December 2026?"))
        self.assertIn("25 December 2026 is a Friday.", date_facts("Is Dec 25, 2026 a weekday?"))
        self.assertIn("10 January 2027 is a Sunday.", date_facts("holiday ends 2027-01-10"))
        self.assertEqual(date_facts("See you on 31 February 2026"), "")   # not a real date
        self.assertEqual(date_facts("Good morning"), "")

    def test_relative_dates_and_day_counts_from_today(self):
        from datetime import date
        from iris.brain.engine import date_facts
        today = date(2026, 12, 22)  # a Tuesday
        self.assertIn("In 10 days from today it will be Friday 1 January 2027.",
                      date_facts("If my exam is in 10 days, what weekday is that?", today))
        self.assertIn("It is 41 days from today.", date_facts("How many days until 1 February 2027?", today))
        facts = date_facts("What's the date next Friday?", today)
        self.assertIn("The coming Friday is 25 December 2026; the one after is 1 January 2027", facts)
        self.assertNotIn("days from today", date_facts("Is 1 February 2027 a Monday?", today))


class ProfileTests(unittest.TestCase):
    setUp, tearDown = agent_loop.AgentLoopTests.setUp, agent_loop.AgentLoopTests.tearDown
    brain = agent_loop.AgentLoopTests.brain

    def test_about_me_note_reaches_every_answer_without_template_hints(self):
        from types import SimpleNamespace
        vault = Path(self.tmp.name) / "vault"
        (vault / "IRIS").mkdir(parents=True)
        (vault / "IRIS" / "About me.md").write_text(
            "---\ntags: iris\n---\n# About me\n<!-- hint: fill this in -->\nMy COMP 248 professor is Dr Lee.\n",
            encoding="utf-8")
        brain, provider = self.brain([answer("Noted.")])
        brain._chat_config = SimpleNamespace(obsidian_vault=str(vault), obsidian_root=None)
        brain.respond("Who teaches my Java course?")
        system = provider.requests[0].messages[0].content
        self.assertIn("My COMP 248 professor is Dr Lee.", system)
        self.assertNotIn("hint: fill this in", system)
        self.assertNotIn("tags: iris", system)

    def test_no_vault_or_note_adds_nothing(self):
        from types import SimpleNamespace
        brain, provider = self.brain([answer("Hello.")])
        brain._chat_config = SimpleNamespace(obsidian_vault=str(Path(self.tmp.name) / "missing"), obsidian_root=None)
        brain.respond("Hello")
        self.assertNotIn("About the owner", provider.requests[0].messages[0].content)


if __name__ == "__main__":
    unittest.main()
