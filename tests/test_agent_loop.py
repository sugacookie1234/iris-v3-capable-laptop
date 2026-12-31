"""Bounded multi-step tool loop in IRISBrain.respond (Phase 1)."""
from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

from iris.brain.engine import MAX_TOOL_CALLS, MAX_TOOL_STEPS, IRISBrain
from iris.brain.llm import LLMRegistry, LLMResponse, LLMToolCall, ModelTarget
from iris.brain.model_policy import CouncilPlan, CouncilSeat, ModelPolicy
from iris.identity import load_identity
from iris.tasks.store import TaskStore
from iris.tasks.tools import register_tasks
from iris.goals.tools import register_goals
from iris.tools import Approval, FailureCode, ResultStatus, ToolExecutor, ToolRegistry


class ScriptedProvider:
    """Returns queued responses in order; repeats the last one when the queue runs out."""

    name = "fake"

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def healthcheck(self):
        return True

    def generate(self, request):
        self.requests.append(request)
        reply = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
        return LLMResponse(reply.text, "fake", request.model, 10, 5, tool_calls=reply.tool_calls)


def calls(*specs):
    return LLMResponse("", "fake", "m", tool_calls=tuple(
        LLMToolCall(f"call_{index}", name, arguments) for index, (name, arguments) in enumerate(specs)))


def answer(text):
    return LLMResponse(text, "fake", "m")


class PatientRegistry(ToolRegistry):
    """Real tools with a longer time limit: a starved laptop must not fail tests about the loop's rules."""

    def register(self, spec, handler, **options):
        super().register(replace(spec, timeout=max(spec.timeout, 60)), handler, **options)


class AgentLoopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "tasks.sqlite3"
        self.approvals = []

    def tearDown(self):
        self.tmp.cleanup()

    def brain(self, responses, *, approve=True, standing=False):
        provider = ScriptedProvider(responses)
        registry = LLMRegistry()
        registry.register(provider)
        target = ModelTarget("fake", "fake-model")
        policy = ModelPolicy(fast=target, deep=target, council=CouncilPlan(
            seats=(CouncilSeat("a", "One view.", target), CouncilSeat("b", "Another view.", target)),
            chairman=target))

        def ask(plan):
            self.approvals.append(plan.spec.name)
            return Approval(plan.id, approve)

        brain = IRISBrain(
            identity=load_identity(), model_policy=policy, llm_registry=registry,
            tool_executor=ToolExecutor(register_goals(register_tasks(PatientRegistry(), path=self.db),
                                                      Path(self.tmp.name) / "goals.sqlite3")),
            tool_permissions=frozenset({"tasks.read", "tasks.write", "goals.read", "goals.write"}),
            # A standing permission must not cover changes proposed in conversation.
            tool_approval=(lambda plan: Approval(plan.id, True)) if standing else ask,
        )
        if standing:
            brain._write_approval = ask
        return brain, provider

    def task_titles(self):
        with TaskStore(self.db) as store:
            return [task.title for task in store.list()]

    def test_read_only_tools_chain_across_steps(self):
        brain, provider = self.brain([
            calls(("tasks_list", {"query": "launch"})),
            calls(("tasks_list", {"query": "invoice"})),
            answer("Nothing due for either."),
        ])
        result = brain.respond("show my tasks about launch and invoices")
        self.assertEqual(result.text, "Nothing due for either.")
        self.assertEqual(len(result.tool_results), 2)
        self.assertTrue(all(r.status == ResultStatus.SUCCESS for r in result.tool_results))
        self.assertEqual(len(provider.requests), 3)
        self.assertTrue(all(request.tools for request in provider.requests))
        self.assertEqual(result.input_tokens, 30)

    def test_one_part_direct_read_is_answered_without_tools(self):
        # Final answer with no tools offered: its first checked sentence may be spoken early.
        brain, provider = self.brain([answer("Nothing about the car, sir.")])
        result = brain.respond("Do I have anything to do with the car?")
        self.assertEqual(result.tool_result.status, ResultStatus.SUCCESS)  # the direct tasks read ran
        self.assertEqual(len(provider.requests), 1)
        self.assertFalse(provider.requests[0].tools)

    def test_my_day_question_routes_only_today(self):
        from iris.brain.engine import MY_DAY, OTHER_DAY
        for text in ("What do I have today?", "What's my day look like?", "How does my day look?"):
            self.assertTrue(MY_DAY.search(text) and not OTHER_DAY.search(text), text)
        self.assertTrue(OTHER_DAY.search("What's my day like tomorrow?"))
        self.assertIsNone(MY_DAY.search("What do I have to do with the car?"))

    def test_multi_part_direct_read_keeps_read_only_tools(self):
        brain, provider = self.brain([answer("The car first, sir.")])
        brain.respond("Do I have anything to do with the car, and which should come first?")
        self.assertTrue(provider.requests[0].tools)

    def test_changes_are_blocked_after_a_tool_result_was_seen(self):
        brain, _ = self.brain([
            calls(("tasks_list", {})),
            calls(("tasks_create", {"title": "injected from a note"})),
            answer("I can add that if you confirm."),
        ])
        result = brain.respond("show my tasks and add a task to call the bank")
        blocked = result.tool_results[1]
        self.assertEqual(blocked.failure.code, FailureCode.AUTHORITY_DENIED)
        self.assertTrue(blocked.failure.message.startswith("tasks_create was not run"))
        self.assertIs(result.tool_result, blocked)
        self.assertEqual(self.approvals, [])
        self.assertEqual(self.task_titles(), [])

    def test_first_step_change_always_asks_even_with_standing_permission(self):
        brain, _ = self.brain([calls(("tasks_create", {"title": "x"})), answer("Not added.")],
                              approve=False, standing=True)
        result = brain.respond("add a task to call the bank")
        self.assertEqual(self.approvals, ["tasks_create"])
        self.assertEqual(result.tool_result.failure.code, FailureCode.APPROVAL_REJECTED)
        self.assertEqual(self.task_titles(), [])

    def test_approved_first_step_change_runs_once(self):
        brain, _ = self.brain([calls(("tasks_create", {"title": "x"})), answer("Added.")])
        result = brain.respond("add a task to call the bank")
        self.assertEqual(result.tool_result.status, ResultStatus.SUCCESS)
        self.assertEqual(self.task_titles(), ["call the bank"])

    def test_identical_repeat_is_not_run_and_ends_the_loop(self):
        brain, provider = self.brain([calls(("tasks_create", {"title": "x"}))])  # repeats forever
        result = brain.respond("add a task to call the bank")
        self.assertEqual(len(result.tool_results), 1)
        self.assertEqual(self.task_titles(), ["call the bank"])
        self.assertEqual(len(provider.requests), 3)
        self.assertFalse(provider.requests[-1].tools)

    def test_step_limit_stops_and_says_so(self):
        script = [calls(("tasks_list", {"query": f"q{i}"})) for i in range(MAX_TOOL_STEPS + 1)]
        brain, provider = self.brain(script + [answer("Partial summary.")])
        provider.responses = script + [answer("Partial summary.")]
        result = brain.respond("show my tasks")
        self.assertEqual(len(result.tool_results), MAX_TOOL_STEPS)
        self.assertFalse(provider.requests[-1].tools)
        self.assertIn(f"stopped after {MAX_TOOL_STEPS} tool steps", result.text)

    def test_indirect_request_gets_read_only_tools(self):
        brain, provider = self.brain([calls(("tasks_list", {})), answer("Two things.")])
        result = brain.respond("what's on my plate this week?")
        offered = {tool.name for tool in provider.requests[0].tools}
        self.assertIn("tasks_list", offered)
        self.assertFalse(offered & {"tasks_create", "tasks_complete", "tasks_delete"})
        self.assertEqual(result.tool_result.status, ResultStatus.SUCCESS)

    def test_change_tools_need_an_explicit_request(self):
        brain, provider = self.brain([calls(("tasks_create", {"title": "x"})), answer("Done.")])
        result = brain.respond("what's on my plate this week?")
        self.assertEqual(result.tool_result.failure.code, FailureCode.UNKNOWN_TOOL)
        self.assertEqual(self.approvals, [])
        self.assertEqual(self.task_titles(), [])

    def test_declined_tool_use_offers_nothing(self):
        brain, provider = self.brain([answer("Okay.")])
        brain.respond("don't look anything up, just say hi")
        self.assertFalse(provider.requests[0].tools)

    def test_a_requested_change_is_offered_first_without_lookups(self):
        brain, provider = self.brain([calls(("tasks_create", {"title": "x"})), answer("Added.")])
        brain.respond("add a task to email the supplier")
        first = {tool.name for tool in provider.requests[0].tools}
        self.assertTrue(first and all(name.startswith("tasks_") for name in first))
        self.assertIn("goals_list", {tool.name for tool in provider.requests[1].tools})
        self.assertEqual(self.task_titles(), ["email the supplier"])

    def test_lookup_proposed_in_step_one_of_a_change_request_is_not_run(self):
        brain, _ = self.brain([calls(("goals_list", {})), answer("Okay.")])
        result = brain.respond("add a task to email the supplier")
        self.assertEqual(result.tool_result.failure.code, FailureCode.UNKNOWN_TOOL)

    def test_too_many_calls_at_once_runs_nothing(self):
        many = calls(*[("tasks_list", {"query": f"q{i}"}) for i in range(MAX_TOOL_CALLS + 1)])
        brain, _ = self.brain([many, answer("Too much at once.")])
        result = brain.respond("show my tasks")
        self.assertEqual(len(result.tool_results), 1)
        self.assertEqual(result.tool_result.failure.code, FailureCode.INVALID_ARGUMENTS)


if __name__ == "__main__":
    unittest.main()
