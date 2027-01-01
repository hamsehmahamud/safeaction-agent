import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

from safeaction_agent import (
    approval_request_message,
    approved_message,
    expired_message,
    parse_approval_reply,
    rejected_message,
)

REQ = SimpleNamespace(
    action_type="payment",
    amount=150,
    currency="USD",
    idempotency_key="payment:INV0001",
)


class TemplateTests(unittest.TestCase):
    def test_english_request_renders_amount_currency_key(self):
        msg = approval_request_message(REQ)
        self.assertIn("payment", msg)
        self.assertIn("150 USD", msg)
        self.assertIn("payment:INV0001", msg)
        self.assertIn("YES", msg)
        self.assertIn("NO", msg)

    def test_somali_request(self):
        msg = approval_request_message(REQ, lang="so")
        self.assertIn("150 USD", msg)
        self.assertIn("payment:INV0001", msg)
        self.assertIn("HAA", msg)
        self.assertIn("MAYA", msg)

    def test_dict_request_and_outcome_messages(self):
        req = {"action_type": "payment", "amount": 5, "currency": "USD", "key": "k1"}
        self.assertIn("k1", approved_message(req))
        self.assertIn("k1", rejected_message(req, lang="so"))
        self.assertIn("k1", expired_message(req))

    def test_unsupported_language(self):
        with self.assertRaises(ValueError):
            approval_request_message(REQ, lang="fr")


class ParserTests(unittest.TestCase):
    def test_yes_no_variants(self):
        for text in ("YES", " yes ", "Yes!", "HAA", "haa."):
            self.assertIs(parse_approval_reply(text), True, text)
        for text in ("NO", " no ", "No.", "MAYA", "maya!"):
            self.assertIs(parse_approval_reply(text), False, text)

    def test_unrecognized_and_empty(self):
        self.assertIsNone(parse_approval_reply("maybe later"))
        self.assertIsNone(parse_approval_reply(""))
        self.assertIsNone(parse_approval_reply("   "))

    def test_pending_key_match_and_mismatch(self):
        self.assertIs(
            parse_approval_reply("YES payment:INV0001", pending_key="payment:INV0001"),
            True,
        )
        self.assertIsNone(
            parse_approval_reply("YES payment:OLD", pending_key="payment:INV0001")
        )
        self.assertIs(parse_approval_reply("HAA", pending_key="payment:INV0001"), True)

    def test_example_runs(self):
        example = Path(__file__).resolve().parents[1] / "examples" / "whatsapp_approval.py"
        result = subprocess.run(
            [sys.executable, str(example)], capture_output=True, text=True, timeout=30
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("HAA", result.stdout)
        self.assertIn("150 USD", result.stdout)


if __name__ == "__main__":
    unittest.main()
