import os
import tempfile
import unittest

from safeaction_agent import (
    ActionGuard,
    AgentGuardrails,
    ApprovalDeniedError,
    BudgetExceededError,
    CostTracker,
    DailyLimitError,
    LoopDetectedError,
    SecurityViolationError,
    UncertainActionError,
    UnknownModelError,
)


class TestCostTracker(unittest.TestCase):
    def test_records_and_summarizes(self):
        tracker = CostTracker(max_budget_usd=0.50)
        cost = tracker.record_usage("gpt-4o-mini", 1200, 450)
        self.assertAlmostEqual(cost, (1200 * 0.15 + 450 * 0.60) / 1_000_000)
        summary = tracker.summary()
        self.assertEqual(summary["total_calls"], 1)
        self.assertEqual(summary["by_model"]["gpt-4o-mini"]["calls"], 1)
        self.assertLess(summary["remaining_budget_usd"], 0.50)

    def test_budget_blocks_before_exceeding(self):
        tracker = CostTracker(max_budget_usd=0.001)
        with self.assertRaises(BudgetExceededError):
            tracker.check_budget("gpt-4o", 1_000_000, 1_000_000)
        with self.assertRaises(BudgetExceededError):
            tracker.record_usage("gpt-4o", 1_000_000, 0)
        self.assertEqual(tracker.call_count, 0)

    def test_unknown_model_and_custom_pricing(self):
        tracker = CostTracker()
        with self.assertRaises(UnknownModelError):
            tracker.record_usage("my-local-model", 100, 100)
        custom = CostTracker(pricing={"my-local-model": {"input": 0, "output": 0}})
        self.assertEqual(custom.record_usage("my-local-model", 100, 100), 0)

    def test_warning_callback_fires_once(self):
        seen = []
        tracker = CostTracker(max_budget_usd=1.0, warn_at_fraction=0.5,
                              on_warning=seen.append,
                              pricing={"m": {"input": 1.0, "output": 0}})
        tracker.record_usage("m", 600_000, 0)
        tracker.record_usage("m", 100_000, 0)
        self.assertEqual(len(seen), 1)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            CostTracker(max_budget_usd=0)
        with self.assertRaises(ValueError):
            CostTracker().record_usage("gpt-4o-mini", -1, 0)


class TestGuardrails(unittest.TestCase):
    def test_repeat_loop(self):
        guard = AgentGuardrails(max_repeats=3)
        guard.check_loop("search:1")
        guard.check_loop("search:1")
        with self.assertRaises(LoopDetectedError):
            guard.check_loop("search:1")

    def test_cycle_loop(self):
        guard = AgentGuardrails(max_repeats=3)
        for action in ("a", "b", "a"):
            guard.check_loop(action)
        with self.assertRaises(LoopDetectedError):
            guard.check_loop("b")

    def test_secret_blocked_and_redacted(self):
        fake_key = "sk-" + "a" * 30  # fake test value, not a real key
        with self.assertRaises(SecurityViolationError):
            AgentGuardrails().sanitize_output(f"key is {fake_key}")
        cleaned = AgentGuardrails(block_secrets=False).sanitize_output(f"key {fake_key}")
        self.assertNotIn(fake_key, cleaned)
        self.assertIn("[REDACTED_SECRET]", cleaned)

    def test_pii_redaction_optional(self):
        guard = AgentGuardrails(redact_pii=True)
        cleaned = guard.sanitize_output("Call +252 63 451 2840 or a@example.com")
        self.assertNotIn("451 2840", cleaned)
        self.assertNotIn("a@example.com", cleaned)
        # Default: PII is left alone (businesses often need to show it).
        self.assertIn("a@example.com", AgentGuardrails().sanitize_output("a@example.com"))


class TestActionGuard(unittest.TestCase):
    def test_duplicate_message_sent_once(self):
        guard = ActionGuard()
        sent = []
        first = guard.execute("whatsapp_message", "receipt:INV0001",
                              lambda: sent.append(1) or "sent")
        second = guard.execute("whatsapp_message", "receipt:INV0001",
                               lambda: sent.append(2) or "sent again")
        self.assertEqual((first, second, sent), ("sent", "sent", [1]))

    def test_persistence_across_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "guard.db")
            ActionGuard(store_path=path).execute(
                "payment", "invoice:INV0001", lambda: "paid",
                amount=100, currency="USD")
            reopened = ActionGuard(store_path=path)
            calls = []
            result = reopened.execute(
                "payment", "invoice:INV0001",
                lambda: calls.append(1) or "paid again",
                amount=100, currency="USD")
            self.assertEqual(result, "paid")
            self.assertEqual(calls, [])
            reopened.close()

    def test_uncertain_action_is_quarantined(self):
        guard = ActionGuard()

        def boom():
            raise TimeoutError("provider timed out")

        with self.assertRaises(TimeoutError):
            guard.execute("payment", "invoice:INV0002", boom,
                          amount=50, currency="USD")
        with self.assertRaises(UncertainActionError):
            guard.execute("payment", "invoice:INV0002", lambda: "retry",
                          amount=50, currency="USD")
        # Human checked: it did NOT happen, so a retry is now allowed.
        guard.resolve_uncertain("invoice:INV0002", happened=False)
        self.assertEqual(
            guard.execute("payment", "invoice:INV0002", lambda: "paid",
                          amount=50, currency="USD"),
            "paid",
        )

    def test_approval_required(self):
        denied = ActionGuard(require_approval_for={"payment"},
                             approve=lambda req: False)
        with self.assertRaises(ApprovalDeniedError):
            denied.execute("payment", "invoice:INV0003", lambda: "paid",
                           amount=10, currency="USD")
        # No callback configured at all: fail closed.
        with self.assertRaises(ApprovalDeniedError):
            ActionGuard(require_approval_for={"payment"}).execute(
                "payment", "invoice:INV0004", lambda: "paid",
                amount=10, currency="USD")

    def test_approval_threshold(self):
        guard = ActionGuard(approval_threshold={"payment": 100},
                            approve=lambda req: False)
        self.assertEqual(
            guard.execute("payment", "invoice:small", lambda: "ok",
                          amount=50, currency="USD"), "ok")
        with self.assertRaises(ApprovalDeniedError):
            guard.execute("payment", "invoice:big", lambda: "ok",
                          amount=150, currency="USD")

    def test_daily_limits(self):
        guard = ActionGuard(max_actions_per_day={"whatsapp_message": 2},
                            max_amount_per_day={"USD": 150})
        guard.execute("whatsapp_message", "r:1", lambda: "ok")
        guard.execute("whatsapp_message", "r:2", lambda: "ok")
        with self.assertRaises(DailyLimitError):
            guard.execute("whatsapp_message", "r:3", lambda: "ok")
        guard.execute("payment", "p:1", lambda: "ok", amount=100, currency="USD")
        with self.assertRaises(DailyLimitError):
            guard.execute("payment", "p:2", lambda: "ok", amount=60, currency="USD")
        audit = guard.audit_today()
        self.assertEqual(audit["totals_by_currency"]["USD"], 100)


if __name__ == "__main__":
    unittest.main()
