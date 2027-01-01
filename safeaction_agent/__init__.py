"""SafeAction Agent: guardrails for AI agents that touch real business.

Budget caps and loop/secret checks for the model, plus idempotency,
human approval and daily limits for payments, messages and other
real-world side effects. Zero dependencies, standard library only.
"""
from .actions import (
    ActionGuard,
    ActionRequest,
    ApprovalDeniedError,
    DailyLimitError,
    DuplicateActionError,
    UncertainActionError,
)
from .guardrails import AgentGuardrails, LoopDetectedError, SecurityViolationError
from .tracker import (
    EXAMPLE_MODEL_PRICING,
    MODEL_PRICING,
    BudgetExceededError,
    CostTracker,
    UnknownModelError,
)

__version__ = "0.1.0"

__all__ = [
    "ActionGuard",
    "ActionRequest",
    "AgentGuardrails",
    "ApprovalDeniedError",
    "BudgetExceededError",
    "CostTracker",
    "DailyLimitError",
    "DuplicateActionError",
    "EXAMPLE_MODEL_PRICING",
    "LoopDetectedError",
    "MODEL_PRICING",
    "SecurityViolationError",
    "UncertainActionError",
    "UnknownModelError",
    "__version__",
]
