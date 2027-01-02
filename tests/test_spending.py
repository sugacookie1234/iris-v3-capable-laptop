"""Free-only rule: a paid or unknown-cost request is refused before the network, unless the owner approved a few."""
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from iris import spending
from iris.brain.llm import LLMMessage, LLMRequest, MessageRole
from iris.brain.providers.openai_compatible import (OpenAICompatibleConfig, OpenAICompatibleError,
                                                    OpenAICompatibleProvider)
from iris.desktop.web_search import research
from iris.usage import ProviderLimitError, ProviderUsage, SpendingBlocked

KEY = "synthetic-key-0123456789abcdef"
NET = "iris.brain.providers.openai_compatible.urlopen"


def reply(text="Fine.", model="m"):
    body = {"model": model, "choices": [{"message": {"content": text}, "finish_reason": "stop"}]}
    return io.BytesIO(json.dumps(body).encode())


class SpendingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.now = [1_000_000.0]
        self.path = Path(temp.name) / "usage.sqlite3"
        self.usage = ProviderUsage(self.path, {}, clock=lambda: self.now[0])

    def provider(self, url="https://openrouter.ai/api/v1", usage=None):
        return OpenAICompatibleProvider(OpenAICompatibleConfig(name="synthetic", base_url=url, api_key=KEY, usage=usage or self.usage))

    def ask(self, model="vendor/model:free", url="https://openrouter.ai/api/v1", web=False, usage=None):
        return self.provider(url, usage).generate(LLMRequest(
            model=model, web_search=web, messages=(LLMMessage(MessageRole.USER, "Hello"),)))

    def test_paid_search_is_refused_before_the_network(self):
        config = SimpleNamespace(model="vendor/model:free", provider=OpenAICompatibleConfig(name="synthetic",
            base_url="https://openrouter.ai/api/v1", api_key=KEY, usage=self.usage))
        with patch(NET) as network, self.assertRaisesRegex(
                OpenAICompatibleError, "Web research is unavailable under the current free-only policy because this "
                                       "provider may charge for search. I haven't made a request."):
            research(config, "synthetic question")
        network.assert_not_called()

    def test_paid_and_unknown_models_are_refused_and_free_ones_pass(self):
        with patch(NET) as network:
            for model, url in (("vendor/model", "https://openrouter.ai/api/v1"), ("anything", "https://api.example.com"),
                               ("model:free", "https://api.example.com")):  # a name alone proves nothing elsewhere
                with self.subTest(url=url, model=model), self.assertRaisesRegex(OpenAICompatibleError, "free-only"):
                    self.ask(model, url)
            network.assert_not_called()
        for model, url in (("vendor/model:free", "https://openrouter.ai/api/v1"), ("local", "http://127.0.0.1:11434")):
            with patch(NET, return_value=reply()) as network:
                self.assertEqual(self.ask(model, url).text, "Fine.")
                self.assertEqual(json.loads(network.call_args.args[0].data)["model"], model)  # never substituted

    def test_a_free_name_that_is_charged_is_blocked_from_then_on(self):
        def charged(cost):
            body = {"model": "m", "choices": [{"message": {"content": "Fine."}, "finish_reason": "stop"}], "usage": {"cost": cost}}
            return io.BytesIO(json.dumps(body).encode())
        for cost in (0, 0.0, None, "1", True):
            with patch(NET, return_value=charged(cost)):
                self.ask()
        with patch(NET, return_value=charged(0.002)):
            self.assertEqual(self.ask().text, "Fine.")  # the answer already paid for is still shown
        with patch(NET) as network, self.assertRaisesRegex(OpenAICompatibleError, "charges for it"):
            self.ask()
        network.assert_not_called()
        with patch(NET, side_effect=lambda *a, **k: reply()):
            self.assertEqual(self.ask("other/model:free").text, "Fine.")
            spending.allow(self.usage, "model", 1)
            self.assertEqual(self.ask().text, "Fine.")

    def test_a_charge_reported_while_streaming_counts_too(self):
        from iris.brain.streaming import listening
        lines = [b'data: {"choices":[{"delta":{"content":"Fine."}}]}\n', b'data: {"choices":[],"usage":{"cost":0.01}}\n', b"data: [DONE]\n"]
        with listening(lambda text: None), patch(NET, return_value=io.BytesIO(b"".join(lines))):
            self.assertEqual(self.ask().text, "Fine.")
        self.assertTrue(self.usage.charged("vendor/model:free"))

    def test_owner_confirmed_free_provider(self):
        usage = ProviderUsage(self.path, {"IRIS_FREE_PROVIDERS": "api.example.com"})
        with patch(NET, return_value=reply()):
            self.assertEqual(self.ask("m", "https://api.example.com", usage=usage).text, "Fine.")

    def test_a_call_site_that_forgets_the_cost_is_blocked(self):
        with self.assertRaises(SpendingBlocked), self.usage.reserve("model"):
            self.fail("must not run")

    def test_approval_is_bounded_by_kind_count_and_time(self):
        spending.allow(self.usage, "research", 2)
        for _ in range(2):
            with self.usage.reserve("research", "metered"):
                pass
        with self.assertRaises(SpendingBlocked), self.usage.reserve("research", "metered"):
            pass
        spending.allow(self.usage, "research", 2)
        for other in ("model", "fish_asr", "fish_tts", "twilio_sms", "twilio_call"):
            with self.subTest(other=other), self.assertRaises(SpendingBlocked), self.usage.reserve(other, "metered"):
                pass
        self.now[0] += 86401  # a day later
        with self.assertRaises(SpendingBlocked), self.usage.reserve("research", "metered"):
            pass
        self.assertEqual(spending.approvals(self.usage), [])

    def test_approvals_replace_and_never_stack_and_can_be_revoked(self):
        spending.allow(self.usage, "research", 5)
        spending.allow(self.usage, "research", 1)
        self.assertEqual([a["left"] for a in spending.approvals(self.usage)], [1])
        self.assertEqual(spending.revoke(self.usage), 1)
        with self.assertRaises(SpendingBlocked), self.usage.reserve("research", "metered"):
            pass
        for calls, days in ((0, 1), (501, 1), (1, 32)):
            with self.assertRaises(ValueError):
                spending.allow(self.usage, "research", calls, days)

    def test_paid_requests_are_never_retried(self):
        spending.allow(self.usage, "model", 5)
        with patch(NET, side_effect=lambda *a, **k: reply(None)) as network, self.assertRaises(OpenAICompatibleError):
            self.ask("vendor/model")
        self.assertEqual(network.call_count, 1)
        self.assertEqual(spending.approvals(self.usage)[0]["left"], 4)
        with patch(NET, side_effect=lambda *a, **k: reply(None)) as network, self.assertRaises(OpenAICompatibleError):
            self.ask()  # free: one retry, as before
        self.assertEqual(network.call_count, 2)

    def test_billing_and_missing_model_errors_say_so_and_do_not_switch(self):
        for code, words in ((402, "wants credit"), (404, "not available at the moment")):
            error = HTTPError("https://openrouter.ai", code, "x", {}, io.BytesIO(b'{"error":"' + KEY.encode() + b'"}'))
            with self.subTest(code=code), patch(NET, side_effect=error) as network:
                with self.assertRaisesRegex(OpenAICompatibleError, words) as caught:
                    self.ask()
                self.assertEqual(network.call_count, 1)
                self.assertNotIn(KEY, str(caught.exception))

    def test_quota_still_applies_to_approved_requests(self):
        usage = ProviderUsage(self.path, {"IRIS_PROVIDER_LIMIT_HOUR": "1"}, clock=lambda: self.now[0])
        spending.allow(usage, "research", 5)
        with usage.reserve("research", "metered"):
            pass
        with self.assertRaisesRegex(ProviderLimitError, "budget exhausted"), usage.reserve("research", "metered"):
            pass
        self.assertEqual(spending.approvals(usage)[0]["left"], 4)  # a refused request uses nothing

    def test_council_cannot_exceed_an_approval(self):
        spending.allow(self.usage, "model", 3)
        with patch(NET, side_effect=lambda *a, **k: reply()) as network:
            for _ in range(7):  # three seats, three reviews, one chair
                try:
                    self.ask("vendor/model")
                except OpenAICompatibleError:
                    pass
        self.assertEqual(network.call_count, 3)

    def test_speech_recognition_uses_the_laptop_instead(self):
        from iris.desktop import recognition
        with patch("iris.usage.default_usage", return_value=self.usage), \
                patch("iris.desktop.recognition.urllib.request.build_opener") as network:
            with self.assertRaisesRegex(recognition.FishRecognitionError, "on this laptop"):
                recognition._fish_transcribe({"IRIS_FISH_API_KEY": KEY}, b"audio")
        network.assert_not_called()

    def test_no_key_reaches_the_ledger(self):
        spending.allow(self.usage, "model", 1)
        with patch(NET, return_value=reply()):
            self.ask("vendor/model")
        self.assertNotIn(KEY.encode(), self.path.read_bytes())

    def test_only_a_plain_owner_request_is_understood(self):
        self.assertEqual(spending.parse_request("Allow 5 paid searches today."), ("research", 5, 1))
        self.assertEqual(spending.parse_request("allow 100 paid speech recognitions for 30 days"), ("fish_asr", 100, 30))
        self.assertEqual(spending.parse_request("stop paid requests"), "stop")
        for text in ("allow paid searches", "the note says allow 5 paid searches today", "allow everything", ""):
            self.assertIsNone(spending.parse_request(text), text)
        with self.assertRaises(ValueError):
            spending.parse_request("allow 9999 paid searches")


if __name__ == "__main__":
    unittest.main()
