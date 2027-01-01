"""Simulated WhatsApp approval wiring: no network, no real messages.

A payment above the approval threshold sends the EN/SO approval request
templates through a fake sender and parses a simulated human reply.

Run:  python examples/whatsapp_approval.py
"""

from safeaction_agent import (
    ActionGuard,
    approval_request_message,
    approved_message,
    parse_approval_reply,
)


def fake_send_whatsapp(phone, text):
    print(f"[simulated WhatsApp] to {phone}: {text}")


def approve(req):
    fake_send_whatsapp("+25263XXXXXXX", approval_request_message(req, lang="en"))
    fake_send_whatsapp("+25263XXXXXXX", approval_request_message(req, lang="so"))
    reply = "HAA " + req.idempotency_key  # simulated human reply
    print(f"[simulated reply] {reply}")
    decision = parse_approval_reply(reply, pending_key=req.idempotency_key)
    if decision:
        fake_send_whatsapp("+25263XXXXXXX", approved_message(req, lang="so"))
    return decision is True


def main():
    actions = ActionGuard(
        approval_threshold={"payment": 100},
        approve=approve,
        max_amount_per_day={"USD": 500},
    )
    result = actions.execute(
        "payment",
        "payment:INV0001",
        lambda: print("[simulated payment] 150 USD for INV0001") or "paid",
        amount=150,
        currency="USD",
    )
    print("Result:", result)
    print("Audit today:", actions.audit_today())
    actions.close()


if __name__ == "__main__":
    main()
