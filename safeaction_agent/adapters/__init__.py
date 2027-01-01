"""Provider adapters: feed API responses straight into CostTracker."""

from .openai import record_openai_usage

__all__ = ["record_openai_usage"]
