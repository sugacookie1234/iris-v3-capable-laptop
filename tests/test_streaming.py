"""Streaming replies: only whole, checked sentences are shown; nothing IRIS would retract."""
import io
import json
import unittest

from iris.brain.streaming import SentenceStream, listener, listening
import tests.test_agent_loop as agent_loop
from tests.test_agent_loop import answer, calls


class SentenceStreamTests(unittest.TestCase):
    def setUp(self):
        self.shown = []
        self.stream = SentenceStream(self.shown.append)

    def test_only_whole_sentences_are_released(self):
        self.stream.feed("Good morn")
        self.stream.feed("Good morning, sir. It is 2.5 deg")
        self.stream.feed("Good morning, sir. It is 2.5 degrees outside. Shall")
        self.assertEqual(self.shown, ["Good morning, sir.", "Good morning, sir. It is 2.5 degrees outside."])

    def test_a_sentence_the_host_would_replace_stops_the_stream(self):
        stream = SentenceStream(self.shown.append, check=lambda text: "tests passed" in text)
        stream.feed("Right away. ")
        stream.feed("Right away. All the tests passed. ")
        stream.feed("Right away. All the tests passed. Anything else? ")
        self.assertEqual(self.shown, ["Right away."])

    def test_speakable_only_on_a_final_answer(self):
        self.stream.feed("Good evening, sir. More")
        self.assertEqual(self.stream.speakable, "")
        self.stream.speak_allowed = True
        self.stream.feed("Good evening, sir. More to come. ")
        self.assertEqual(self.stream.speakable, "Good evening, sir. More to come.")
        self.stream.retract()
        self.assertEqual(self.stream.speakable, "")

    def test_a_guarded_sentence_is_never_spoken_early(self):
        stream = SentenceStream(self.shown.append, check=lambda text: "tests passed" in text)
        stream.speak_allowed = True
        stream.feed("Right, sir. All tests passed. ")
        self.assertEqual(stream.speakable, "")
        stream.feed("Right, sir. All tests passed. Anything else? ")
        self.assertEqual(stream.speakable, "")

    def test_retract_clears_what_was_shown(self):
        self.stream.feed("Let me look that up. ")
        self.stream.retract()
        self.assertEqual(self.shown, ["Let me look that up.", ""])

    def test_a_failing_window_never_breaks_the_answer(self):
        def broken(_):
            raise OSError("window closed")
        SentenceStream(broken).feed("Hello. ")  # no exception


class ProviderStreamTests(unittest.TestCase):
    def provider(self):
        from iris.brain.providers.openai_compatible import OpenAICompatibleConfig, OpenAICompatibleProvider
        fields = OpenAICompatibleConfig.__dataclass_fields__
        config = OpenAICompatibleConfig(**{k: v for k, v in {
            "name": "test", "base_url": "https://example.test", "api_key": "k", "timeout_seconds": 5,
        }.items() if k in fields})
        return OpenAICompatibleProvider(config)

    @staticmethod
    def events(*chunks):
        lines = [b"data: " + json.dumps(c).encode() + b"\n\n" for c in chunks] + [b"data: [DONE]\n\n"]
        return io.BytesIO(b"".join(lines))

    def test_text_is_reported_as_it_arrives_and_rebuilt_whole(self):
        seen = []
        stream = self.events({"model": "m", "choices": [{"delta": {"content": "Hello"}}]},
                             {"choices": [{"delta": {"content": ", sir."}, "finish_reason": "stop"}],
                              "usage": {"prompt_tokens": 5, "completion_tokens": 3}})
        rebuilt = self.provider()._collect_stream(stream, seen.append)
        self.assertEqual(seen, ["Hello", "Hello, sir."])
        self.assertEqual(rebuilt["choices"][0]["message"]["content"], "Hello, sir.")
        self.assertEqual(rebuilt["usage"]["completion_tokens"], 3)

    def test_tool_calls_are_assembled_and_signalled_once(self):
        seen = []
        stream = self.events(
            {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "tasks_", "arguments": "{\"qu"}}]}}]},
            {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"name": "list", "arguments": "ery\": \"car\"}"}}]}}]},
            {"choices": [{"delta": {}, "finish_reason": "tool_calls"}]})
        rebuilt = self.provider()._collect_stream(stream, seen.append)
        call = rebuilt["choices"][0]["message"]["tool_calls"][0]
        self.assertEqual((call["id"], call["function"]["name"]), ("c1", "tasks_list"))
        self.assertEqual(json.loads(call["function"]["arguments"]), {"query": "car"})
        self.assertEqual(seen, [None])

    def test_an_error_event_is_a_provider_error(self):
        stream = self.events({"error": {"message": "rate limited"}})
        with self.assertRaises(Exception) as caught:
            self.provider()._collect_stream(stream, lambda _: None)
        self.assertIn("rate limited", str(caught.exception))


class EngineStreamTests(unittest.TestCase):
    setUp, tearDown = agent_loop.AgentLoopTests.setUp, agent_loop.AgentLoopTests.tearDown
    brain = agent_loop.AgentLoopTests.brain

    def run_with(self, script, text, *, scripted_text, after_tools=True):
        """The scripted provider has no network; emulate a streaming provider via the listener."""
        brain, provider = self.brain(script)
        shown, flags = [], []
        brain._stream = SentenceStream(shown.append)
        brain._stream_after_tools = after_tools
        original = provider.generate

        def generate(request):
            flags.append(listener() is not None)
            response = original(request)
            tell = listener()
            if tell is not None:
                if response.tool_calls:
                    tell(scripted_text)
                    tell(None)
                else:
                    tell(response.text)
            return response

        provider.generate = generate
        brain.respond(text)
        return shown, flags

    def test_text_written_while_tools_are_offered_is_never_speakable(self):
        brain, provider = self.brain([calls(("tasks_list", {})), answer("Two tasks, sir. ")])
        stream = SentenceStream(lambda _t: None)
        brain._stream, brain._stream_after_tools = stream, True
        allowed, original = [], provider.generate

        def generate(request):
            allowed.append(stream.speak_allowed)
            response = original(request)
            tell = listener()
            if tell is not None:
                tell(response.text or "Done, I checked. ")
            return response
        provider.generate = generate
        brain.respond("show my tasks")
        self.assertEqual(allowed, [False, False])
        self.assertEqual(stream.speakable, "")

    def test_text_before_a_tool_call_is_retracted(self):
        shown, flags = self.run_with([calls(("tasks_list", {})), answer("Two tasks, sir. ")],
                                     "show my tasks", scripted_text="Done, I checked. ")
        self.assertEqual(shown, ["Done, I checked.", "", "Two tasks, sir."])
        self.assertEqual(flags, [True, True])

    def test_no_streaming_after_tools_when_the_host_replaces_tool_answers(self):
        shown, flags = self.run_with([calls(("tasks_list", {})), answer("Two tasks, sir. ")],
                                     "show my tasks", scripted_text="", after_tools=False)
        self.assertEqual(flags, [True, False])
        self.assertNotIn("Two tasks, sir.", shown)

    def test_no_streaming_after_a_failed_tool(self):
        shown, flags = self.run_with([calls(("no_such_tool", {})), answer("I added it, sir. ")],
                                     "show my tasks", scripted_text="")
        self.assertEqual(flags[-1], False)
        self.assertNotIn("I added it, sir.", shown)


class EarlySpeechSettingTests(unittest.TestCase):
    def test_off_switch_keeps_speech_for_the_full_answer(self):
        from types import SimpleNamespace
        from iris.desktop.runtime import DesktopRuntime
        stream = SentenceStream(lambda _t: None)
        stream.speak_allowed = True
        stream.feed("Good evening, sir. ")
        for value, expected in (("on", "Good evening, sir."), ("off", "")):
            host = SimpleNamespace(brain=SimpleNamespace(_stream=stream), settings={"IRIS_EARLY_SPEECH": value})
            self.assertEqual(DesktopRuntime.partial_reply(host)["speak"], expected)


if __name__ == "__main__":
    unittest.main()
