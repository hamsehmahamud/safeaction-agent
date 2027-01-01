"""Cost and token tracking with a hard budget cap.

Prices change. The built-in table is only an example starting point;
pass your provider's current prices through ``pricing=`` for real use.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Optional


class BudgetExceededError(Exception):
    """Raised before a call/record would exceed the allocated budget."""


class UnknownModelError(ValueError):
    """Raised when no price is known for a model and policy is 'raise'."""


# USD per 1M tokens. EXAMPLE prices from the original blueprint --
# verify against your provider before relying on them.
EXAMPLE_MODEL_PRICING: Dict[str, Dict[str, float]] = {
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "claude-3-5-sonnet": {"input": 3.00, "output": 15.00},
    "gemini-2.5-flash": {"input": 0.075, "output": 0.30},
}

# Backwards-compatible name from the blueprint.
MODEL_PRICING = EXAMPLE_MODEL_PRICING


@dataclass
class CostTracker:
    """Track LLM spend and stop before the budget is exceeded.

    >>> tracker = CostTracker(max_budget_usd=0.50)
    >>> tracker.estimate_cost("gpt-4o-mini", 1200, 450) > 0
    True
    """

    max_budget_usd: float = 1.00
    pricing: Optional[Mapping[str, Mapping[str, float]]] = None
    unknown_model: str = "raise"  # "raise" or "fallback"
    fallback_pricing: Mapping[str, float] = field(
        default_factory=lambda: {"input": 1.00, "output": 3.00}
    )
    warn_at_fraction: float = 0.8
    on_warning: Optional[Callable[[dict], None]] = None

    total_cost_usd: float = field(default=0.0, init=False)
    total_input_tokens: int = field(default=0, init=False)
    total_output_tokens: int = field(default=0, init=False)
    call_count: int = field(default=0, init=False)
    history: List[dict] = field(default_factory=list, init=False)
    _warned: bool = field(default=False, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.max_budget_usd <= 0:
            raise ValueError("max_budget_usd must be greater than 0")
        if self.unknown_model not in ("raise", "fallback"):
            raise ValueError("unknown_model must be 'raise' or 'fallback'")
        if not 0 < self.warn_at_fraction <= 1:
            raise ValueError("warn_at_fraction must be in (0, 1]")
        table = dict(EXAMPLE_MODEL_PRICING)
        if self.pricing:
            for model, price in self.pricing.items():
                if price["input"] < 0 or price["output"] < 0:
                    raise ValueError(f"prices for {model!r} cannot be negative")
                table[model] = {"input": float(price["input"]), "output": float(price["output"])}
        self._pricing = table

    def _price(self, model: str) -> Mapping[str, float]:
        if model in self._pricing:
            return self._pricing[model]
        if self.unknown_model == "fallback":
            return self.fallback_pricing
        raise UnknownModelError(
            f"No pricing for model {model!r}. Pass pricing={{'{model}': "
            "{'input': ..., 'output': ...}}} (USD per 1M tokens), "
            "or set unknown_model='fallback'."
        )

    @staticmethod
    def _validate_tokens(input_tokens: int, output_tokens: int) -> None:
        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("token counts cannot be negative")

    def estimate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Estimate USD cost without recording anything."""
        self._validate_tokens(input_tokens, output_tokens)
        price = self._price(model)
        return (input_tokens * price["input"] + output_tokens * price["output"]) / 1_000_000

    def check_budget(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Pre-flight check: raise if this call would exceed the budget.

        Call this *before* sending the request, using your worst-case
        token estimate, so an expensive call never starts.
        Returns the estimated cost.
        """
        cost = self.estimate_cost(model, input_tokens, output_tokens)
        with self._lock:
            if self.total_cost_usd + cost > self.max_budget_usd:
                raise BudgetExceededError(
                    f"Budget limit of ${self.max_budget_usd:.4f} would be exceeded: "
                    f"spent ${self.total_cost_usd:.4f} + estimated ${cost:.4f}."
                )
        return cost

    def record_usage(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Record one completed call. Raises instead of exceeding budget."""
        cost = self.estimate_cost(model, input_tokens, output_tokens)
        with self._lock:
            if self.total_cost_usd + cost > self.max_budget_usd:
                raise BudgetExceededError(
                    f"Budget limit of ${self.max_budget_usd:.4f} exceeded! "
                    f"Attempted total: ${self.total_cost_usd + cost:.4f}"
                )
            self.total_cost_usd += cost
            self.total_input_tokens += input_tokens
            self.total_output_tokens += output_tokens
            self.call_count += 1
            self.history.append(
                {
                    "model": model,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "cost_usd": round(cost, 6),
                }
            )
            should_warn = (
                not self._warned
                and self.on_warning is not None
                and self.total_cost_usd >= self.warn_at_fraction * self.max_budget_usd
            )
            if should_warn:
                self._warned = True
            summary = self._summary_locked() if should_warn else None
        if should_warn and summary is not None and self.on_warning is not None:
            self.on_warning(summary)
        return cost

    def _summary_locked(self) -> dict:
        by_model: Dict[str, dict] = {}
        for row in self.history:
            entry = by_model.setdefault(
                row["model"], {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
            )
            entry["calls"] += 1
            entry["input_tokens"] += row["input_tokens"]
            entry["output_tokens"] += row["output_tokens"]
            entry["cost_usd"] = round(entry["cost_usd"] + row["cost_usd"], 6)
        return {
            "total_calls": self.call_count,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "remaining_budget_usd": round(self.max_budget_usd - self.total_cost_usd, 6),
            "by_model": by_model,
        }

    def summary(self) -> dict:
        with self._lock:
            return self._summary_locked()
