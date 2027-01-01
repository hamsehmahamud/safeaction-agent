"""Simulated order agent: no network, no real orders.

Shows a budget check, an approval threshold for large orders, daily
limits, and a duplicate order attempt being blocked by the
idempotency key.

Run:  python examples/order_agent.py
"""

from safeaction_agent import ActionGuard, CostTracker, DailyLimitError

created = []


def fake_create_order(order_id, item, total, currency):
    created.append(order_id)
    print(f"[simulated order] {order_id}: {item} ({total} {currency})")
    return "created"


def main():
    tracker = CostTracker(max_budget_usd=0.50)
    tracker.check_budget("gpt-4o-mini", input_tokens=2000, output_tokens=500)
    tracker.record_usage("gpt-4o-mini", input_tokens=1200, output_tokens=450)

    actions = ActionGuard(
        approval_threshold={"order": 200},  # human approves orders > $200
        approve=lambda req: print(
            f"[simulated approval] order {req.amount} {req.currency} "
            f"({req.idempotency_key}) approved by a human"
        )
        or True,
        max_actions_per_day={"order": 2},
        max_amount_per_day={"USD": 1000},
    )

    # A $250 order is above the approval threshold, so approval runs first.
    for attempt in range(3):
        actions.execute(
            "order",
            "order:ORD0001",
            lambda: fake_create_order("ORD0001", "2x rice 25kg", 250, "USD"),
            amount=250,
            currency="USD",
        )
        print(f"attempt {attempt + 1}: {len(created)} order(s) created so far")
    if created == ["ORD0001"]:
        print("Duplicate order blocked: ORD0001 was created exactly once.")

    actions.execute(
        "order",
        "order:ORD0002",
        lambda: fake_create_order("ORD0002", "1x sugar 50kg", 80, "USD"),
        amount=80,
        currency="USD",
    )
    # The daily cap is 2 orders, so a third distinct order is blocked.
    try:
        actions.execute(
            "order",
            "order:ORD0003",
            lambda: fake_create_order("ORD0003", "1x flour 50kg", 60, "USD"),
            amount=60,
            currency="USD",
        )
    except DailyLimitError as exc:
        print("Daily limit blocked the order:", exc)

    print("LLM summary:", tracker.summary())
    print("Audit today:", actions.audit_today())
    actions.close()


if __name__ == "__main__":
    main()
