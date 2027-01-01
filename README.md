# SafeAction Agent

<p align="center"><img src="website/logo.svg" alt="SafeAction Agent — Shield + Once Check logo" width="180"></p>


[![License: MIT](https://img.shields.io/badge/License-MIT-teal.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](pyproject.toml)
[![Tests](https://github.com/hamsehmahamud/safeaction-agent/actions/workflows/test.yml/badge.svg)](https://github.com/hamsehmahamud/safeaction-agent/actions/workflows/test.yml)

**Safe actions for AI agents that touch real business.**

🌐 Website: https://safeaction-agent.vercel.app · 📦 PyPI: https://pypi.org/project/safeaction-agent/

A budget cap stops a runaway LLM bill. It does **not** stop the mistakes
small businesses actually feel:

- the same invoice paid twice after a network timeout,
- the same WhatsApp receipt sent five times after a restart,
- an agent approving its own large payment,
- 500 messages sent in one day because a loop never stopped,
- an API key leaked into a customer-facing reply.

`SafeAction Agent` guards both sides — the model *and* the real-world
actions — with **zero dependencies** (Python standard library only),
no account, no proxy, and nothing sent anywhere.

Built by [Xaliye Tech Solution](https://xaliye-tech-solution.vercel.app/)
from real ERP, fuel-station and transport systems, where a duplicated
payment or message is a real customer problem — not a log line.

## Examples

Simulated, copy-paste examples (no network, no real money or messages). Each one shows a budget check, an approval threshold, daily limits, and a duplicate attempt being blocked:

- [Payment agent](examples/payment_agent.py) — `python examples/payment_agent.py`
- [WhatsApp receipts](examples/whatsapp_receipts.py) — `python examples/whatsapp_receipts.py`
- [Order agent](examples/order_agent.py) — `python examples/order_agent.py`
- [Business agent](examples/business_agent.py) — `python examples/business_agent.py`

## Features

| Guard | What it stops |
|---|---|
| **Budget cap** | LLM spend over your USD limit; pre-flight `check_budget()` before an expensive call starts |
| **Loop detection** | Same action repeated, and A→B→A→B cycles |
| **Secret scanning** | OpenAI / Google / GitHub / AWS / Slack keys, private keys and bearer tokens blocked or redacted in output |
| **Duplicate-action protection** | A payment/message/order with the same business ID (`invoice:INV0001`) runs **at most once** — replays return the first result |
| **Crash safety** | With a SQLite store, an action that started but never finished is quarantined for a human check instead of silently re-running |
| **Human approval** | Payments/messages/deletes require your approval callback, optionally only above an amount threshold |
| **Daily limits** | Max actions per type per day; max total per currency per day (USD, SLSH, BIR, KES, …) |
| **Audit trail** | Counts and totals per day; payloads stored only as a hash, never message bodies or secrets |

## Install

```bash
pip install safeaction-agent
```

For local development:

```bash
git clone https://github.com/hamsehmahamud/safeaction-agent.git
cd safeaction-agent
pip install -e .
python -m safeaction_agent demo
```

Requires Python 3.9+.

## Quick start

```python
from safeaction_agent import ActionGuard, AgentGuardrails, CostTracker

tracker = CostTracker(max_budget_usd=0.50)          # hard LLM budget
guard = AgentGuardrails(max_repeats=3)              # loops + secrets
actions = ActionGuard(
    store_path="agent-guard.db",                    # survives restarts
    approval_threshold={"payment": 100},            # human approves > $100
    approve=lambda req: ask_owner(req),             # your approval UI/WhatsApp
    max_actions_per_day={"whatsapp_message": 200},
    max_amount_per_day={"USD": 500},
)

guard.check_loop("lookup_customer:INV0001")
tracker.check_budget("gpt-4o-mini", input_tokens=2000, output_tokens=500)
# ... call your LLM ...
tracker.record_usage("gpt-4o-mini", input_tokens=1200, output_tokens=450)
reply = guard.sanitize_output(llm_reply)            # blocks leaked keys

# Even if the agent retries, restarts or replays, the customer
# receives this receipt exactly once.
actions.execute(
    "whatsapp_message", "receipt:INV0001",
    lambda: send_whatsapp(customer_phone, receipt_text),
)

print(tracker.summary())
print(actions.audit_today())
```

Key rules:

- **Idempotency keys** must be stable business identity
  (`invoice:INV0001`, `order:ORD0007`), never a mutable value like the
  amount alone — two different $50 payments must not collapse into one.
- **Pricing changes.** The built-in model prices are examples. Pass your
  provider's current prices: `CostTracker(pricing={"my-model": {"input": 1.0, "output": 3.0}})`
  (USD per 1M tokens). Unknown models raise by default instead of
  silently guessing.
- **Uncertain actions:** if the wrapped function raises (for example a
  timeout after the provider may have processed a payment), the action
  is quarantined. Check what really happened, then call
  `resolve_uncertain(key, happened=True/False)`. It never auto-retries.
- This library cannot make an external payment system exactly-once by
  itself. Where a provider supports its own idempotency key, pass the
  same key there too.

## CLI

```bash
python -m safeaction_agent demo
python -m safeaction_agent scan path/to/log.txt      # exit 1 if secrets found
python -m safeaction_agent estimate gpt-4o-mini 1200 450
```

## Examples

- [`examples/business_agent.py`](examples/business_agent.py) — simulated
  WhatsApp receipt + approval + daily limits, no network and no real sending.

## Roadmap

- [x] PyPI release
- [ ] Adapters: OpenAI / Gemini / Anthropic response objects, LangChain & CrewAI tools
- [ ] WhatsApp approval-message templates
- [ ] Optional Redis/Postgres store for multi-worker agents

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Please never paste real API keys, customer phone numbers or payment
details into issues, tests or logs. Use fake values.

## License

[MIT](LICENSE) © Hamse Mohamoud Ismail — Xaliye Tech Solution
