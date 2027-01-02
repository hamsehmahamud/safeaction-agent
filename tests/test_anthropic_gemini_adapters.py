import unittest
from types import SimpleNamespace

from safeaction_agent import BudgetExceededError, CostTracker
from safeaction_agent.adapters import record_anthropic_usage, record_gemini_usage


class TestAnthropicAdapter(unittest.TestCase):
    def test_dict_and_object_responses(self):
        tracker = CostTracker(max_budget_usd=0.50)
        record_anthropic_usage(
            tracker,
            {
                "model": "claude-3-5-sonnet",
                "usage": {"input_tokens": 1200, "output_tokens": 450},
            },
        )
        record_anthropic_usage(
            tracker,
            SimpleNamespace(
                model="claude-3-5-sonnet",
                usage=SimpleNamespace(input_tokens=100, output_tokens=50),
            ),
        )
        summary = tracker.summary()
        self.assertEqual(summary["total_calls"], 2)
        self.assertEqual(summary["total_input_tokens"], 1300)
        self.assertEqual(summary["total_output_tokens"], 500)

    def test_missing_fields_raise_clear_error(self):
        tracker = CostTracker(max_budget_usd=0.50)
        with self.assertRaisesRegex(ValueError, "missing response.usage"):
            record_anthropic_usage(tracker, {"model": "claude-3-5-sonnet"})
        with self.assertRaisesRegex(ValueError, "missing usage.output_tokens"):
            record_anthropic_usage(
                tracker,
                {"model": "claude-3-5-sonnet", "usage": {"input_tokens": 1}},
            )
        self.assertEqual(tracker.summary()["total_calls"], 0)

    def test_over_budget_raises_before_recording(self):
        tracker = CostTracker(max_budget_usd=0.000001)
        with self.assertRaises(BudgetExceededError):
            record_anthropic_usage(
                tracker,
                {
                    "model": "claude-3-opus",
                    "usage": {"input_tokens": 100000, "output_tokens": 100000},
                },
            )
        self.assertEqual(tracker.summary()["total_calls"], 0)


class TestGeminiAdapter(unittest.TestCase):
    def test_dict_and_object_responses(self):
        tracker = CostTracker(max_budget_usd=0.50)
        record_gemini_usage(
            tracker,
            {
                "usage_metadata": {
                    "prompt_token_count": 1200,
                    "candidates_token_count": 450,
                }
            },
            "gemini-2.5-flash",
        )
        record_gemini_usage(
            tracker,
            SimpleNamespace(
                usage_metadata=SimpleNamespace(
                    prompt_token_count=100, candidates_token_count=50
                ),
                model_version="gemini-2.5-flash",
            ),
        )
        summary = tracker.summary()
        self.assertEqual(summary["total_calls"], 2)
        self.assertEqual(summary["total_input_tokens"], 1300)
        self.assertEqual(summary["total_output_tokens"], 500)

    def test_missing_fields_or_model_raise_clear_error(self):
        tracker = CostTracker(max_budget_usd=0.50)
        with self.assertRaisesRegex(ValueError, "missing response.usage_metadata"):
            record_gemini_usage(tracker, {}, "gemini-2.5-flash")
        with self.assertRaisesRegex(ValueError, "does not carry a model name"):
            record_gemini_usage(
                tracker,
                {
                    "usage_metadata": {
                        "prompt_token_count": 1,
                        "candidates_token_count": 1,
                    }
                },
            )
        self.assertEqual(tracker.summary()["total_calls"], 0)

    def test_over_budget_raises_before_recording(self):
        tracker = CostTracker(max_budget_usd=0.000001)
        with self.assertRaises(BudgetExceededError):
            record_gemini_usage(
                tracker,
                {
                    "usage_metadata": {
                        "prompt_token_count": 1000000,
                        "candidates_token_count": 1000000,
                    }
                },
                "gemini-2.5-pro",
            )
        self.assertEqual(tracker.summary()["total_calls"], 0)


if __name__ == "__main__":
    unittest.main()
