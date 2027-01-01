"""Additional guardrail coverage: cycles, secret patterns, daily limits.

All secret-looking values below are obviously fake test fixtures built by
repeating a single character; none is a real credential.
"""

import unittest

from safeaction_agent import (
    ActionGuard,
    AgentGuardrails,
    DailyLimitError,
    LoopDetectedError,
    SecurityViolationError,
)


class TestCycleDetection(unittest.TestCase):
    def test_two_step_cycle(self):
        guard = AgentGuardrails()
        for action in ("fetch:a", "fetch:b", "fetch:a"):
            guard.check_loop(action)
        with self.assertRaises(LoopDetectedError):
            guard.check_loop("fetch:b")

    def test_longer_cycles(self):
        for cycle in (("a", "b", "c"), ("a", "b", "c", "d")):
            with self.subTest(cycle=cycle):
                guard = AgentGuardrails()
                for action in cycle + cycle[:-1]:
                    guard.check_loop(action)
                with self.assertRaises(LoopDetectedError):
                    guard.check_loop(cycle[-1])

    def test_near_miss_sequences_do_not_raise(self):
        guard = AgentGuardrails()
        # Revisiting actions without completing two full identical passes.
        for action in ("a", "b", "a", "c", "a", "b", "c", "a", "b", "d"):
            guard.check_loop(action)

    def test_reset_loops_clears_history(self):
        guard = AgentGuardrails()
        for action in ("a", "b", "a"):
            guard.check_loop(action)
        guard.reset_loops()
        guard.check_loop("b")  # would complete A-B-A-B without the reset


FAKE_SECRETS = {
    "openai_key": "sk-" + "a" * 30,
    "google_api_key": "AIza" + "a" * 35,
    "github_token": "ghp_" + "a" * 36,
    "github_pat": "github_pat_" + "a" * 20,
    "aws_access_key": "AKIA" + "A" * 16,
    "slack_token": "xoxb-" + "a" * 10,
    "private_key": "-----BEGIN RSA PRIVATE KEY-----",
    "bearer_token": "Bearer " + "a" * 20,
}


class TestSecretPatterns(unittest.TestCase):
    def test_each_pattern_type_is_detected(self):
        guard = AgentGuardrails()
        for name, fake_value in FAKE_SECRETS.items():
            with self.subTest(pattern=name):
                self.assertEqual(guard.find_secrets(f"value: {fake_value}"), [name])

    def test_redaction_never_leaks_the_value(self):
        guard = AgentGuardrails(block_secrets=False)
        for name, fake_value in FAKE_SECRETS.items():
            with self.subTest(pattern=name):
                cleaned = guard.sanitize_output(f"before {fake_value} after")
                self.assertNotIn(fake_value, cleaned)
                self.assertIn("[REDACTED_SECRET]", cleaned)
                self.assertTrue(cleaned.startswith("before "))
                self.assertTrue(cleaned.endswith(" after"))

    def test_blocked_error_names_type_not_value(self):
        fake_value = FAKE_SECRETS["github_token"]
        with self.assertRaises(SecurityViolationError) as ctx:
            AgentGuardrails().sanitize_output(f"token {fake_value}")
        self.assertIn("github_token", str(ctx.exception))
        self.assertNotIn(fake_value, str(ctx.exception))

    def test_clean_text_passes_unchanged(self):
        guard = AgentGuardrails()
        text = "Invoice INV0001 paid; receipt sent to the customer."
        self.assertEqual(guard.find_secrets(text), [])
        self.assertEqual(guard.sanitize_output(text), text)


class TestDailyLimits(unittest.TestCase):
    def test_count_limit_is_per_action_type(self):
        guard = ActionGuard(max_actions_per_day={"whatsapp_message": 2})
        guard.execute("whatsapp_message", "r:1", lambda: "ok")
        guard.execute("whatsapp_message", "r:2", lambda: "ok")
        with self.assertRaises(DailyLimitError):
            guard.execute("whatsapp_message", "r:3", lambda: "ok")
        # A different action type has its own (unlimited) budget.
        self.assertEqual(guard.execute("payment", "p:1", lambda: "ok"), "ok")

    def test_amount_limit_per_currency(self):
        guard = ActionGuard(
            max_amount_per_day={"USD": 100, "SLSH": 5000, "BIR": 3000}
        )
        guard.execute("payment", "usd:1", lambda: "ok", amount=60, currency="USD")
        # Reaching the cap exactly is allowed.
        guard.execute("payment", "usd:2", lambda: "ok", amount=40, currency="usd")
        with self.assertRaises(DailyLimitError):
            guard.execute("payment", "usd:3", lambda: "ok", amount=1, currency="USD")
        # Other currencies are tracked independently.
        guard.execute("payment", "slsh:1", lambda: "ok", amount=5000, currency="SLSH")
        with self.assertRaises(DailyLimitError):
            guard.execute("payment", "slsh:2", lambda: "ok", amount=1, currency="SLSH")
        guard.execute("payment", "bir:1", lambda: "ok", amount=2999, currency="BIR")
        audit = guard.audit_today()
        self.assertEqual(
            audit["totals_by_currency"], {"USD": 100, "SLSH": 5000, "BIR": 2999}
        )

    def test_limits_reset_on_a_new_day(self):
        guard = ActionGuard(
            max_actions_per_day={"whatsapp_message": 1},
            max_amount_per_day={"USD": 50},
        )
        guard.execute("whatsapp_message", "r:1", lambda: "ok")
        guard.execute("payment", "p:1", lambda: "ok", amount=50, currency="USD")
        with self.assertRaises(DailyLimitError):
            guard.execute("whatsapp_message", "r:2", lambda: "ok")
        # Simulate the day rolling over: yesterday's rows no longer count.
        for row in guard._memory.values():
            row["day"] = "2000-01-01"
        self.assertEqual(guard.execute("whatsapp_message", "r:2", lambda: "ok"), "ok")
        self.assertEqual(
            guard.execute("payment", "p:2", lambda: "ok", amount=50, currency="USD"),
            "ok",
        )


if __name__ == "__main__":
    unittest.main()
