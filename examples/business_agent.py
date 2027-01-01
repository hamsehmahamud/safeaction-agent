"""Simulated business agent: no network, no real money, no real messages.

Run:  python examples/business_agent.py
"""
from safeaction_agent import ActionGuard, AgentGuardrails, CostTracker


def fake_send_whatsapp(phone, text):
    print(f"[simulated WhatsApp] to {phone}: {text}")
    return "sent"


def main():
    tracker = CostTracker(max_budget_usd=0.50)
    guard = AgentGuardrails(max_repeats=3)
    actions = ActionGuard(
        store_path="safeaction-agent-demo.db",  # survives restarts; delete to reset
        approval_threshold={"payment": 100},  # human approves payments > $100
        approve=lambda req: input(
            f"Approve {req.action_type} {req.amount} {req.currency} "
            f"({req.idempotency_key})? [y/N] "
        ).strip().lower() == "y",
        max_actions_per_day={"whatsapp_message": 200},
        max_amount_per_day={"USD": 500, "SLSH": 4_250_000},
    )

    guard.check_loop("lookup_customer:INV0001")
    tracker.check_budget("gpt-4o-mini", input_tokens=2000, output_tokens=500)
    tracker.record_usage("gpt-4o-mini", input_tokens=1200, output_tokens=450)

    # The agent retries three times (timeout, restart, replay).
    # The customer still receives exactly one receipt.
    for _ in range(3):
        actions.execute(
            "whatsapp_message", "receipt:INV0001",
            lambda: fake_send_whatsapp("+25263XXXXXXX", "Receipt INV0001: $50 paid"),
        )

    print("LLM summary:", tracker.summary())
    print("Audit today:", actions.audit_today())
    actions.close()


if __name__ == "__main__":
    main()
