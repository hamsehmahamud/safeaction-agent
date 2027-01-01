"""Duck-typed OpenAI response usage adapter (no ``openai`` dependency).

Feed an OpenAI API response -- dict or object style -- straight into a
:class:`~safeaction_agent.tracker.CostTracker`:

    from safeaction_agent import CostTracker
    from safeaction_agent.adapters import record_openai_usage

    tracker = CostTracker(max_budget_usd=0.50)

    # Pre-flight: check the budget *before* making the call, using your
    # worst-case token estimate, so an expensive call never starts.
    tracker.check_budget("gpt-4o-mini", input_tokens=2000, output_tokens=500)

    response = client.chat.completions.create(...)  # your OpenAI call
    cost_usd = record_openai_usage(tracker, response)
"""

from __future__ import annotations

from typing import Any, Optional

from ..tracker import CostTracker

__all__ = ["record_openai_usage"]

_MISSING = object()


def _get(obj: Any, name: str) -> Any:
    """Read ``name`` from a dict or an object; return ``_MISSING`` if absent."""
    if isinstance(obj, dict):
        return obj.get(name, _MISSING)
    return getattr(obj, name, _MISSING)


def _require(obj: Any, name: str, where: str) -> Any:
    value = _get(obj, name)
    if value is _MISSING or value is None:
        raise ValueError(
            f"OpenAI response is missing {where}.{name}; "
            "cannot record usage without it."
        )
    return value


def record_openai_usage(
    tracker: CostTracker,
    response: Any,
    model: Optional[str] = None,
) -> float:
    """Record one OpenAI response's token usage in ``tracker``.

    Reads ``usage.prompt_tokens`` / ``usage.completion_tokens`` (falling
    back to the Responses API's ``input_tokens`` / ``output_tokens``) and
    ``model`` from a dict- or object-style response, then calls
    ``tracker.record_usage(...)``. Returns the recorded cost in USD.

    Raises ``ValueError`` with a clear message when ``usage``, the token
    counts, or ``model`` are missing, and ``BudgetExceededError`` --
    before recording anything -- when the call would exceed the budget.
    Pass ``model=`` to override the model name from the response.
    """
    usage = _require(response, "usage", "response")
    prompt_tokens = _get(usage, "prompt_tokens")
    if prompt_tokens is _MISSING or prompt_tokens is None:
        prompt_tokens = _require(usage, "input_tokens", "usage")
    completion_tokens = _get(usage, "completion_tokens")
    if completion_tokens is _MISSING or completion_tokens is None:
        completion_tokens = _require(usage, "output_tokens", "usage")
    if model is None:
        model = _require(response, "model", "response")
    # Pre-flight so an over-budget response raises before anything is
    # recorded (record_usage enforces the same cap as a backstop).
    tracker.check_budget(model, int(prompt_tokens), int(completion_tokens))
    return tracker.record_usage(model, int(prompt_tokens), int(completion_tokens))
