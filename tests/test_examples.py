"""The usage examples must run standalone and block duplicates."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = {
    "payment_agent.py": "Duplicate payment blocked",
    "whatsapp_receipts.py": "Duplicate receipt blocked",
    "order_agent.py": "Duplicate order blocked",
}


class TestExamples(unittest.TestCase):
    def test_each_example_runs_and_blocks_the_duplicate(self):
        for name, expected in EXAMPLES.items():
            with self.subTest(example=name):
                env = dict(os.environ, PYTHONPATH=str(ROOT))
                result = subprocess.run(
                    [sys.executable, str(ROOT / "examples" / name)],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    cwd=ROOT,
                    env=env,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(expected, result.stdout)
                self.assertIn("Daily limit blocked", result.stdout)


if __name__ == "__main__":
    unittest.main()
