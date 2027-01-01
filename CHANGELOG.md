# Changelog

## 0.1.0 — Unreleased

- `CostTracker`: hard USD budget, pre-flight `check_budget()`, custom
  pricing, unknown-model policy, 80% warning callback, per-model summary.
- `AgentGuardrails`: repeated-action and A→B→A→B cycle loop detection;
  secret blocking/redaction (OpenAI, Google, GitHub, AWS, Slack, private
  keys, bearer tokens); optional PII blocking/redaction.
- `ActionGuard`: duplicate payment/message/order protection with stable
  business idempotency keys, optional SQLite persistence across restarts,
  crash/uncertain-action quarantine, human approval (with amount
  thresholds), daily action and per-currency amount limits, audit totals.
- CLI: `demo`, `scan`, `estimate`. Zero dependencies, Python 3.9+.
