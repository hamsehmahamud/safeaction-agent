"""Duck-typed Gemini response usage adapter (no SDK dependency).

    tracker.check_budget("gemini-2.5-flash", input_tokens=2000, output_tokens=500)
    response = client.models.generate_content(...)  # your Gemini call
    cost_usd = record_gemini_usage(tracker, response, "gemini-2.5-flash")
"""

from __future__ import annotations

from typing import Any, Optional

from ..tracker import CostTracker
from ._usage import get, record_usage_fields, require

__all__ = ["record_gemini_usage"]


def record_gemini_usage(
    tracker: CostTracker,
    response: Any,
    model: Optional[str] = None,
) -> float:
    """Record one Gemini response's ``usage_metadata`` in ``tracker``.

    Gemini responses do not reliably carry the model name, so pass it as
    ``model`` (falling back to ``response.model_version`` when present).
    Missing fields raise a clear ``ValueError``; unknown-model and budget
    behavior match ``CostTracker``, and an over-budget response raises
    before anything is recorded.
    """
    metadata = require(response, "usage_metadata", "response", "Gemini")
    if model is None:
        model = get(response, "model_version")
        if not isinstance(model, str) or not model:
            raise ValueError(
                "Gemini response does not carry a model name; "
                "pass model=... to record_gemini_usage()."
            )
    return record_usage_fields(
        tracker,
        model,
        require(metadata, "prompt_token_count", "usage_metadata", "Gemini"),
        require(metadata, "candidates_token_count", "usage_metadata", "Gemini"),
    )
