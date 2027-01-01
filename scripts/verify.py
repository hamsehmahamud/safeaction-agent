#!/usr/bin/env python3
"""SafeAction Agent local verification runner (zero dependencies).

Run before opening a Pull Request:

    python scripts/verify.py

It checks, in order:
  1. Import check   - the package imports cleanly.
  2. Test suite     - python -m unittest discover -s tests
  3. Demo           - python -m safeaction_agent demo

Then it prints a CORRECT / INCORRECT report summary.
Exit code 0 = all checks CORRECT, 1 = something INCORRECT.
See docs/VERIFICATION.md for the full verification flow.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(name, argv):
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    print(f"\n=== {name} ===")
    print("$ " + " ".join(argv))
    result = subprocess.run(argv, cwd=ROOT, env=env, text=True,
                            capture_output=True, timeout=600)
    tail = (result.stdout + result.stderr).strip().splitlines()
    for line in tail[-8:]:
        print(line)
    ok = result.returncode == 0
    print(f"-> {'CORRECT' if ok else 'INCORRECT'} (exit {result.returncode})")
    return ok


def main():
    checks = [
        ("Import check",
         [sys.executable, "-c",
          "import safeaction_agent; print(safeaction_agent.__version__)"]),
        ("Test suite",
         [sys.executable, "-m", "unittest", "discover", "-s", "tests"]),
        ("Demo",
         [sys.executable, "-m", "safeaction_agent", "demo"]),
    ]
    results = [(name, run(name, argv)) for name, argv in checks]

    print("\n================ VERIFICATION REPORT ================")
    for name, ok in results:
        print(f"{'✅ CORRECT  ' if ok else '❌ INCORRECT'}  {name}")
    passed = sum(1 for _, ok in results if ok)
    print(f"Result: {passed}/{len(results)} checks correct")
    if passed == len(results):
        print("VERDICT: CORRECT - ready for Pull Request and CI.")
        return 0
    print("VERDICT: INCORRECT - fix the failing check on your branch, "
          "run again. Do not ask for merge yet.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
