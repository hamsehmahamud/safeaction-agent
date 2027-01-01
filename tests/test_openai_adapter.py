import unittest
from types import SimpleNamespace

from safeaction_agent import BudgetExceededError, CostTracker
from safeaction_agent.adapters import record_openai_usage


class TestRecordOpenAIUsage(unittest.TestCase):
    def test_dict_response(self):
        tracker = CostTracker(max_budget_usd=0.50)
        response = {
            "model": "gpt-4o-mini",
            "usage": {"prompt_tokens": 1200, "completion_tokens": 450},
        }
        cost = record_openai_usage(tracker, response)
        self.assertGreater(cost, 0)
        summary = tracker.summary()
        self.assertEqual(summary["total_calls"], 1)
        self.assertEqual(summary["total_input_tokens"], 1200)
        self.assertEqual(summary["total_output_tokens"], 450)
        self.assertIn("gpt-4o-mini", summary["by_model"])

    def test_object_response(self):
        tracker = CostTracker(max_budget_usd=0.50)
        response = SimpleNamespace(
            model="gpt-4o-mini",
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=50),
        )
        record_openai_usage(tracker, response)
        self.assertEqual(tracker.summary()["total_calls"], 1)

    def test_responses_api_token_names(self):
        tracker = CostTracker(max_budget_usd=0.50)
        response = {
            "model": "gpt-4o-mini",
            "usage": {"input_tokens": 10, "output_tokens": 5},
        }
        record_openai_usage(tracker, response)
        self.assertEqual(tracker.summary()["total_input_tokens"], 10)

    def test_missing_usage_raises_clear_error(self):
        tracker = CostTracker(max_budget_usd=0.50)
        with self.assertRaisesRegex(ValueError, "missing response.usage"):
            record_openai_usage(tracker, {"model": "gpt-4o-mini"})
        self.assertEqual(tracker.summary()["total_calls"], 0)

    def test_missing_tokens_or_model_raises_clear_error(self):
        tracker = CostTracker(max_budget_usd=0.50)
        with self.assertRaisesRegex(ValueError, "missing usage"):
            record_openai_usage(
                tracker, {"model": "gpt-4o-mini", "usage": {"prompt_tokens": 1}}
            )
        with self.assertRaisesRegex(ValueError, "missing response.model"):
            record_openai_usage(
                tracker,
                {"usage": {"prompt_tokens": 1, "completion_tokens": 1}},
            )
        self.assertEqual(tracker.summary()["total_calls"], 0)

    def test_model_override(self):
        tracker = CostTracker(max_budget_usd=0.50)
        response = {"usage": {"prompt_tokens": 10, "completion_tokens": 5}}
        record_openai_usage(tracker, response, model="gpt-4o-mini")
        self.assertEqual(tracker.summary()["total_calls"], 1)

    def test_over_budget_raises_before_recording(self):
        tracker = CostTracker(max_budget_usd=0.000001)
        response = {
            "model": "gpt-4o",
            "usage": {"prompt_tokens": 100000, "completion_tokens": 100000},
        }
        with self.assertRaises(BudgetExceededError):
            record_openai_usage(tracker, response)
        summary = tracker.summary()
        self.assertEqual(summary["total_calls"], 0)
        self.assertEqual(summary["total_cost_usd"], 0)


if __name__ == "__main__":
    unittest.main()
