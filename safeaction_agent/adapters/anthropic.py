"""Duck-typed Anthropic response usage adapter (no SDK dependency).

    tracker.check_budget("claude-3-5-sonnet", input_tokens=2000, output_tokens=500)
    response = client.messages.create(...)  # your Anthropic call
    cost_usd = record_anthropic_usage(tracker, response)
"""

from __future__ import annotations

from typing import Any, Optional

from ..tracker import CostTracker
from ._usage import record_usage_fields, require

__all__ = ["record_anthropic_usage"]


def record_anthropic_usage(
    tracker: CostTracker,
    response: Any,
    model: Optional[str] = None,
) -> float:
    """Record one Anthropic response's ``usage`` in ``tracker``.

    Reads ``usage.input_tokens`` / ``usage.output_tokens`` and ``model``
    from a dict- or object-style response. Missing fields raise a clear
    ``ValueError``; unknown-model and budget behavior match
    ``CostTracker`` (clear error, or the configured fallback pricing),
    and an over-budget response raises before anything is recorded.
    """
    usage = require(response, "usage", "response", "Anthropic")
    if model is None:
        model = require(response, "model", "response", "Anthropic")
    return record_usage_fields(
        tracker,
        model,
        require(usage, "input_tokens", "usage", "Anthropic"),
        require(usage, "output_tokens", "usage", "Anthropic"),
    )
