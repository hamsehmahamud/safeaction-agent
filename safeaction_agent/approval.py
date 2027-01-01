"""WhatsApp approval message templates (EN + SO) and reply parser.

Pure text builders/parsers -- no WhatsApp API dependency. Wire them to
``ActionGuard``'s approval callback by sending the request template with
your own sender and parsing the human's reply::

    def approve(req):
        send_whatsapp(approval_request_message(req))
        reply = wait_for_reply()  # your transport
        return parse_approval_reply(reply, pending_key=req.idempotency_key) is True
"""

from __future__ import annotations

import re
from typing import Any, Optional

__all__ = [
    "approval_request_message",
    "approved_message",
    "rejected_message",
    "expired_message",
    "parse_approval_reply",
]

_YES = {"yes", "y", "approve", "approved", "ok", "haa", "ha"}
_NO = {"no", "n", "reject", "rejected", "maya", "ma"}


def _field(request: Any, name: str, default: Any = None) -> Any:
    if isinstance(request, dict):
        return request.get(name, default)
    return getattr(request, name, default)


def _check_lang(lang: str) -> str:
    lang = lang.lower()
    if lang not in ("en", "so"):
        raise ValueError(f"Unsupported language {lang!r}; use 'en' or 'so'.")
    return lang


def _money(amount: Any, currency: Any) -> str:
    return f"{amount} {currency}".strip()


def approval_request_message(request: Any, lang: str = "en") -> str:
    """Render an approval request from an approval request object/dict."""
    action = _field(request, "action_type", _field(request, "action", "action"))
    amount = _money(_field(request, "amount", ""), _field(request, "currency", ""))
    key = _field(request, "idempotency_key", _field(request, "key", ""))
    if _check_lang(lang) == "so":
        return (
            f"Oggolaansho ayaa loo baahan yahay: {action} {amount}. "
            f"Furaha: {key}. Ku jawaab HAA si aad u oggolaato, "
            f"ama MAYA si aad u diido."
        )
    return (
        f"Approval needed: {action} {amount}. Key: {key}. "
        "Reply YES to approve or NO to reject."
    )


def approved_message(request: Any, lang: str = "en") -> str:
    key = _field(request, "idempotency_key", _field(request, "key", ""))
    if _check_lang(lang) == "so":
        return f"Waad oggolaatay: {key}. Ficilka waa la fulinayaa."
    return f"Approved: {key}. The action will proceed."


def rejected_message(request: Any, lang: str = "en") -> str:
    key = _field(request, "idempotency_key", _field(request, "key", ""))
    if _check_lang(lang) == "so":
        return f"Waad diiday: {key}. Ficilka lama fulin doono."
    return f"Rejected: {key}. The action will not proceed."


def expired_message(request: Any, lang: str = "en") -> str:
    key = _field(request, "idempotency_key", _field(request, "key", ""))
    if _check_lang(lang) == "so":
        return f"Oggolaanshaha {key} wuu dhacay. Ficilka lama fulin."
    return f"Approval expired: {key}. The action was not performed."


def parse_approval_reply(
    text: str, pending_key: Optional[str] = None
) -> Optional[bool]:
    """Map a human reply to True (approve), False (reject), or None.

    Accepts YES/NO and Somali HAA/MAYA, case/whitespace/punctuation
    variants, optionally followed by the pending key (``YES payment:1``).
    When ``pending_key`` is given and the reply names a different key,
    returns None so a stale reply cannot approve the wrong action.
    """
    if not text:
        return None
    tokens = re.findall(r"[^\s,;:!?.]+", text.strip().lower())
    if not tokens:
        return None
    decision = None
    if tokens[0] in _YES:
        decision = True
    elif tokens[0] in _NO:
        decision = False
    else:
        return None
    if pending_key is not None and len(tokens) > 1:
        if tokens[1] != pending_key.lower():
            return None
    return decision
