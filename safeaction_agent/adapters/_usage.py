"""Shared duck-typed field access for provider usage adapters."""

from __future__ import annotations

from typing import Any

from ..tracker import CostTracker

_MISSING = object()


def get(obj: Any, name: str) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, _MISSING)
    return getattr(obj, name, _MISSING)


def require(obj: Any, name: str, where: str, provider: str) -> Any:
    value = get(obj, name)
    if value is _MISSING or value is None:
        raise ValueError(
            f"{provider} response is missing {where}.{name}; "
            "cannot record usage without it."
        )
    return value


def record_usage_fields(
    tracker: CostTracker,
    model: str,
    input_tokens: Any,
    output_tokens: Any,
) -> float:
    """Check the budget, then record; over-budget raises before recording."""
    tracker.check_budget(model, int(input_tokens), int(output_tokens))
    return tracker.record_usage(model, int(input_tokens), int(output_tokens))
