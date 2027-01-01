"""Loop detection and secret/PII scanning for agent output.

This is a safety net, not a guarantee: pattern scanning catches common
leaked credentials, but never put secrets in prompts or logs and always
use a real secret manager / provider-side controls as well.
"""
from __future__ import annotations

import re
from collections import deque
from typing import Dict, List, Optional, Tuple


class LoopDetectedError(Exception):
    """Raised when the agent repeats itself instead of making progress."""


class SecurityViolationError(Exception):
    """Raised when a secret (or blocked PII) is found in agent output."""


# name -> pattern. Patterns are deliberately specific to limit false alarms.
SECRET_PATTERNS: Dict[str, str] = {
    "openai_key": r"sk-(?:proj-)?[A-Za-z0-9_\-]{20,}",
    "google_api_key": r"AIza[0-9A-Za-z_\-]{35}",
    "github_token": r"(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}",
    "github_pat": r"github_pat_[A-Za-z0-9_]{20,}",
    "aws_access_key": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    "slack_token": r"xox[baprs]-[A-Za-z0-9\-]{10,}",
    "private_key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "bearer_token": r"(?i)\bBearer\s+[A-Za-z0-9_\-\.]{20,}",
}

PII_PATTERNS: Dict[str, str] = {
    "email": r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b",
    # Somali (+252) and generic international numbers, e.g. +252 63 451 2840
    "phone": r"\+\d{1,3}[\s\-]?\d{2,4}(?:[\s\-]?\d{3,4}){1,3}\b",
}


class AgentGuardrails:
    """Detect loops and scan output before it reaches a user or a log.

    >>> guard = AgentGuardrails(max_repeats=3)
    >>> guard.sanitize_output("Report is ready.")
    'Report is ready.'
    """

    def __init__(
        self,
        max_repeats: int = 3,
        block_secrets: bool = True,
        block_pii: bool = False,
        redact_pii: bool = False,
        window: int = 20,
    ) -> None:
        if max_repeats < 2:
            raise ValueError("max_repeats must be at least 2")
        if window < max_repeats:
            raise ValueError("window must be >= max_repeats")
        self.max_repeats = max_repeats
        self.block_secrets = block_secrets
        self.block_pii = block_pii
        self.redact_pii = redact_pii
        self._recent: deque = deque(maxlen=window)
        self._secret_res = {n: re.compile(p) for n, p in SECRET_PATTERNS.items()}
        self._pii_res = {n: re.compile(p) for n, p in PII_PATTERNS.items()}

    # -- loops ---------------------------------------------------------
    def check_loop(self, action_signature: str) -> None:
        """Call before each tool/action. Raises on repeat or A-B-A-B cycle.

        Use a stable signature such as ``"search_database:customer_123"``
        or ``"send_whatsapp:+25263...:invoice_INV0001"`` (hash phone
        numbers in your own logs if they are sensitive).
        """
        signature = action_signature.strip()
        if not signature:
            raise ValueError("action_signature cannot be empty")
        self._recent.append(signature)
        recent = list(self._recent)

        if len(recent) >= self.max_repeats and len(set(recent[-self.max_repeats:])) == 1:
            raise LoopDetectedError(
                f"Infinite loop detected: agent repeated '{signature}' "
                f"{self.max_repeats} times in a row."
            )

        # Cycle: A B A B (two full passes of a 2-step cycle), or longer
        # cycles repeated twice, e.g. A B C A B C.
        for size in (2, 3, 4):
            needed = size * 2
            if len(recent) >= needed:
                tail = recent[-needed:]
                if tail[:size] == tail[size:] and len(set(tail[:size])) > 1:
                    raise LoopDetectedError(
                        f"Loop cycle detected: {' -> '.join(tail[:size])} repeated."
                    )

    def reset_loops(self) -> None:
        self._recent.clear()

    # -- secrets / PII --------------------------------------------------
    def find_secrets(self, text: str) -> List[str]:
        """Return the *names* of secret types found (never the values)."""
        return [name for name, rx in self._secret_res.items() if rx.search(text)]

    def find_pii(self, text: str) -> List[str]:
        return [name for name, rx in self._pii_res.items() if rx.search(text)]

    def sanitize_output(self, text: str) -> str:
        """Block or redact secrets; optionally block/redact PII."""
        found = self.find_secrets(text)
        if found and self.block_secrets:
            raise SecurityViolationError(
                "Blocked output containing exposed secret(s): " + ", ".join(found)
            )
        result = text
        for rx in self._secret_res.values():
            result = rx.sub("[REDACTED_SECRET]", result)

        pii_found = self.find_pii(result)
        if pii_found and self.block_pii:
            raise SecurityViolationError(
                "Blocked output containing PII: " + ", ".join(pii_found)
            )
        if self.redact_pii:
            for name, rx in self._pii_res.items():
                result = rx.sub(f"[REDACTED_{name.upper()}]", result)
        return result
