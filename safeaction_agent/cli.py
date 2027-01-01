"""Small CLI: demo, secret scan, and cost estimate. No network calls."""
from __future__ import annotations

import argparse
import sys

from . import AgentGuardrails, CostTracker


def _demo() -> int:
    from . import ActionGuard

    tracker = CostTracker(max_budget_usd=0.50)
    guard = AgentGuardrails(max_repeats=3)
    actions = ActionGuard(
        require_approval_for={"payment"},
        approve=lambda req: True,  # demo only: a human would decide here
        max_actions_per_day={"whatsapp_message": 100},
        max_amount_per_day={"USD": 500},
    )
    guard.check_loop("search_database:customer_123")
    cost = tracker.record_usage("gpt-4o-mini", 1200, 450)
    print(f"LLM call cost: ${cost:.6f}")
    print(guard.sanitize_output("Here is your summary report."))

    sent = []
    for _ in range(3):  # agent retries / restarts and tries again
        result = actions.execute(
            "whatsapp_message", "receipt:INV0001",
            lambda: sent.append("receipt") or "sent",
        )
    print(f"WhatsApp receipt attempts: 3, actually sent: {len(sent)} ({result})")
    print("Summary:", tracker.summary())
    print("Audit today:", actions.audit_today())
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="safeaction-agent")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="run a local demo (no network, no real sending)")

    scan = sub.add_parser("scan", help="scan a text file for leaked secrets")
    scan.add_argument("path")

    est = sub.add_parser("estimate", help="estimate one LLM call's USD cost")
    est.add_argument("model")
    est.add_argument("input_tokens", type=int)
    est.add_argument("output_tokens", type=int)

    args = parser.parse_args(argv)
    if args.command == "demo":
        return _demo()
    if args.command == "scan":
        with open(args.path, "r", encoding="utf-8", errors="replace") as fh:
            found = AgentGuardrails().find_secrets(fh.read())
        if found:
            print("Secrets found (types only):", ", ".join(found))
            return 1
        print("No known secret patterns found.")
        return 0
    if args.command == "estimate":
        tracker = CostTracker(max_budget_usd=1_000_000)
        cost = tracker.estimate_cost(args.model, args.input_tokens, args.output_tokens)
        print(f"Estimated cost: ${cost:.6f} (example pricing -- verify with provider)")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
