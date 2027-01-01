"""Simulated WhatsApp receipts: no network, no real messages.

Shows a budget check, daily message limits, and a duplicate receipt
attempt being blocked by the idempotency key. Approval thresholds apply
to payments, so this example keeps the threshold configured for the
payment that triggers each receipt.

Run:  python examples/whatsapp_receipts.py
"""

from safeaction_agent import ActionGuard, CostTracker, DailyLimitError

sent = []


def fake_send_whatsapp(phone, text):
    sent.append((phone, text))
    print(f"[simulated WhatsApp] to {phone}: {text}")
    return "sent"


def main():
    tracker = CostTracker(max_budget_usd=0.50)
    tracker.check_budget("gpt-4o-mini", input_tokens=2000, output_tokens=500)
    tracker.record_usage("gpt-4o-mini", input_tokens=1200, output_tokens=450)

    actions = ActionGuard(
        approval_threshold={"payment": 100},
        approve=lambda req: True,  # simulated human approval
        max_actions_per_day={"whatsapp_message": 2},
        max_amount_per_day={"USD": 500},
    )

    receipt = "Receipt INV0001: $50 paid. Thank you!"
    for attempt in range(3):
        actions.execute(
            "whatsapp_message",
            "receipt:INV0001",
            lambda: fake_send_whatsapp("+25263XXXXXXX", receipt),
        )
        print(f"attempt {attempt + 1}: {len(sent)} message(s) sent so far")
    if len(sent) == 1:
        print("Duplicate receipt blocked: the customer got exactly one message.")

    actions.execute(
        "whatsapp_message",
        "receipt:INV0002",
        lambda: fake_send_whatsapp("+25263XXXXXXX", "Receipt INV0002: $25 paid."),
    )
    # The daily cap is 2 messages, so a third distinct receipt is blocked.
    try:
        actions.execute(
            "whatsapp_message",
            "receipt:INV0003",
            lambda: fake_send_whatsapp("+25263XXXXXXX", "Receipt INV0003: $10 paid."),
        )
    except DailyLimitError as exc:
        print("Daily limit blocked the message:", exc)

    print("LLM summary:", tracker.summary())
    print("Audit today:", actions.audit_today())
    actions.close()


if __name__ == "__main__":
    main()
