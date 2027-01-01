"""Simulated payment agent: no network, no real money.

Shows a budget check, an approval threshold, daily limits, and a duplicate
payment attempt being blocked by the idempotency key.

Run:  python examples/payment_agent.py
"""

from safeaction_agent import ActionGuard, CostTracker, DailyLimitError

calls = {"count": 0}


def fake_pay(invoice, amount, currency):
    calls["count"] += 1
    print(f"[simulated payment] {amount} {currency} for {invoice}")
    return "paid"


def main():
    tracker = CostTracker(max_budget_usd=0.50)
    tracker.check_budget("gpt-4o-mini", input_tokens=2000, output_tokens=500)
    tracker.record_usage("gpt-4o-mini", input_tokens=1200, output_tokens=450)

    actions = ActionGuard(
        approval_threshold={"payment": 100},  # human approves payments > $100
        approve=lambda req: print(
            f"[simulated approval] {req.amount} {req.currency} "
            f"({req.idempotency_key}) approved by a human"
        )
        or True,
        max_actions_per_day={"payment": 10},
        max_amount_per_day={"USD": 200},
    )

    # $150 is above the approval threshold, so approval runs first.
    actions.execute(
        "payment",
        "payment:INV0001",
        lambda: fake_pay("INV0001", 150, "USD"),
        amount=150,
        currency="USD",
    )
    # The agent retries after a timeout: the duplicate is blocked and the
    # cached result is returned without paying twice.
    actions.execute(
        "payment",
        "payment:INV0001",
        lambda: fake_pay("INV0001", 150, "USD"),
        amount=150,
        currency="USD",
    )
    if calls["count"] == 1:
        print("Duplicate payment blocked: INV0001 was paid exactly once.")

    # A second, different payment would exceed the $200 daily amount cap.
    try:
        actions.execute(
            "payment",
            "payment:INV0002",
            lambda: fake_pay("INV0002", 100, "USD"),
            amount=100,
            currency="USD",
        )
    except DailyLimitError as exc:
        print("Daily limit blocked the payment:", exc)

    print("LLM summary:", tracker.summary())
    print("Audit today:", actions.audit_today())
    actions.close()


if __name__ == "__main__":
    main()
