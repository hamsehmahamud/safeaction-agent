"""Guard real-world side effects: payments, messages, orders, deletes.

An LLM budget cap does not stop the expensive business mistakes:
the same invoice paid twice after a timeout, the same WhatsApp receipt
sent five times after a restart, or an agent approving its own payment.

``ActionGuard`` wraps those actions with:

* **Idempotency** -- a stable business key (``invoice:INV0001``) runs
  at most once. A replay returns the first result instead of re-sending.
* **Crash safety** -- with ``store_path`` (SQLite), an action that was
  started but never finished is *quarantined*: it is never silently
  re-run, because it may already have happened. A human checks first.
* **Human approval** -- money/message/delete actions can require an
  approval callback, optionally only above an amount threshold.
* **Daily limits** -- max actions per type per day and max total amount
  per currency per day (e.g. USD, SLSH, BIR, KES).
* **Audit trail** -- who/what/when/amount/status, with the payload
  stored only as a hash. Secrets and message bodies are not stored.

Honest limit: this cannot make an external payment system exactly-once
by itself. Pass the same idempotency key to providers that support one.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional


class DuplicateActionError(Exception):
    """The same idempotency key was already completed."""


class UncertainActionError(Exception):
    """An action started but its outcome is unknown; check manually."""


class ApprovalDeniedError(Exception):
    """A required human approval was not given."""


class DailyLimitError(Exception):
    """A daily action-count or amount limit would be exceeded."""


def _hash(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


@dataclass
class ActionRequest:
    action_type: str  # e.g. "payment", "whatsapp_message", "delete"
    idempotency_key: str  # stable business identity, e.g. "invoice:INV0001"
    amount: Optional[float] = None
    currency: Optional[str] = None  # e.g. "USD", "SLSH", "BIR"
    description: str = ""


class ActionGuard:
    """Wrap side-effecting agent actions.

    >>> guard = ActionGuard(require_approval_for={"payment"},
    ...                     approve=lambda req: True)
    >>> sent = []
    >>> guard.execute("whatsapp_message", "receipt:INV0001",
    ...               lambda: sent.append("hi") or "sent")
    'sent'
    >>> guard.execute("whatsapp_message", "receipt:INV0001",
    ...               lambda: sent.append("again") or "sent again")
    'sent'
    >>> sent
    ['hi']
    """

    def __init__(
        self,
        store_path: Optional[str] = None,
        store: Any = None,
        require_approval_for: Optional[set] = None,
        approve: Optional[Callable[[ActionRequest], bool]] = None,
        approval_threshold: Optional[Dict[str, float]] = None,
        max_actions_per_day: Optional[Dict[str, int]] = None,
        max_amount_per_day: Optional[Dict[str, float]] = None,
    ) -> None:
        self.require_approval_for = set(require_approval_for or set())
        self.approve = approve
        self.approval_threshold = dict(approval_threshold or {})
        self.max_actions_per_day = dict(max_actions_per_day or {})
        self.max_amount_per_day = dict(max_amount_per_day or {})
        self._lock = threading.Lock()
        if store is not None and store_path:
            raise ValueError("Pass either store_path or store, not both")
        self._store = store
        self._memory: Dict[str, dict] = {}
        self._db: Optional[sqlite3.Connection] = None
        if store_path:
            self._db = sqlite3.connect(store_path, check_same_thread=False)
            self._db.execute(
                """CREATE TABLE IF NOT EXISTS actions (
                    idempotency_key TEXT PRIMARY KEY,
                    action_type TEXT NOT NULL,
                    amount REAL, currency TEXT,
                    status TEXT NOT NULL,
                    result_json TEXT,
                    payload_hash TEXT,
                    day TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )"""
            )
            self._db.commit()

    # -- storage --------------------------------------------------------
    def _get(self, key: str) -> Optional[dict]:
        if self._store is not None:
            return self._store.get(key)
        if self._db is None:
            row = self._memory.get(key)
            return dict(row) if row else None
        cur = self._db.execute(
            "SELECT idempotency_key, action_type, amount, currency, status,"
            " result_json, day FROM actions WHERE idempotency_key = ?",
            (key,),
        )
        row = cur.fetchone()
        if not row:
            return None
        return {
            "idempotency_key": row[0], "action_type": row[1], "amount": row[2],
            "currency": row[3], "status": row[4],
            "result": json.loads(row[5]) if row[5] is not None else None,
            "day": row[6],
        }

    def _put(self, req: ActionRequest, status: str, result: Any = None,
             payload: Any = None) -> None:
        if self._store is not None:
            self._store.put(req, status, result=result, payload=payload)
            return
        now = datetime.now(timezone.utc).isoformat()
        if self._db is None:
            self._memory[req.idempotency_key] = {
                "idempotency_key": req.idempotency_key,
                "action_type": req.action_type, "amount": req.amount,
                "currency": req.currency, "status": status,
                "result": result, "day": _today(),
                "payload_hash": _hash(payload) if payload is not None else None,
            }
            return
        self._db.execute(
            """INSERT INTO actions (idempotency_key, action_type, amount,
                   currency, status, result_json, payload_hash, day,
                   created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(idempotency_key) DO UPDATE SET
                   status = excluded.status,
                   result_json = excluded.result_json,
                   updated_at = excluded.updated_at""",
            (
                req.idempotency_key, req.action_type, req.amount, req.currency,
                status,
                json.dumps(result, default=str) if result is not None else None,
                _hash(payload) if payload is not None else None,
                _today(), now, now,
            ),
        )
        self._db.commit()

    def _rows_today(self) -> list:
        if self._store is not None:
            return self._store.rows_today()
        if self._db is None:
            return [r for r in self._memory.values() if r["day"] == _today()]
        cur = self._db.execute(
            "SELECT action_type, amount, currency, status FROM actions WHERE day = ?",
            (_today(),),
        )
        return [
            {"action_type": r[0], "amount": r[1], "currency": r[2], "status": r[3]}
            for r in cur.fetchall()
        ]

    def _claim(self, req: ActionRequest, payload: Any = None) -> bool:
        if self._store is not None and hasattr(self._store, "claim"):
            return self._store.claim(req, payload=payload)
        self._put(req, "started", payload=payload)
        return True

    # -- checks ---------------------------------------------------------
    def _check_approval(self, req: ActionRequest) -> None:
        threshold = self.approval_threshold.get(req.action_type)
        needs = req.action_type in self.require_approval_for
        if threshold is not None:
            needs = req.amount is not None and req.amount > threshold
        if not needs:
            return
        if self.approve is None:
            raise ApprovalDeniedError(
                f"'{req.action_type}' requires human approval but no "
                "approve= callback was configured."
            )
        if not self.approve(req):
            raise ApprovalDeniedError(
                f"Human approval denied for '{req.action_type}' "
                f"({req.idempotency_key})."
            )

    def _check_daily_limits(self, req: ActionRequest) -> None:
        rows = [r for r in self._rows_today() if r["status"] in ("started", "completed")]
        limit = self.max_actions_per_day.get(req.action_type)
        if limit is not None:
            count = sum(1 for r in rows if r["action_type"] == req.action_type)
            if count >= limit:
                raise DailyLimitError(
                    f"Daily limit reached: {count}/{limit} '{req.action_type}' actions today."
                )
        if req.amount is not None and req.currency:
            cap = self.max_amount_per_day.get(req.currency.upper())
            if cap is not None:
                spent = sum(
                    r["amount"] or 0 for r in rows
                    if (r["currency"] or "").upper() == req.currency.upper()
                )
                if spent + req.amount > cap:
                    raise DailyLimitError(
                        f"Daily {req.currency.upper()} limit would be exceeded: "
                        f"{spent:g} + {req.amount:g} > {cap:g}."
                    )

    # -- main entry point ----------------------------------------------
    def execute(
        self,
        action_type: str,
        idempotency_key: str,
        fn: Callable[[], Any],
        amount: Optional[float] = None,
        currency: Optional[str] = None,
        description: str = "",
        payload: Any = None,
        on_duplicate: str = "return",  # "return" first result, or "raise"
    ) -> Any:
        """Run ``fn`` at most once for ``idempotency_key``.

        Key on stable business identity (order/invoice/receipt ID),
        never on a mutable value such as the amount alone.
        """
        if not action_type.strip() or not idempotency_key.strip():
            raise ValueError("action_type and idempotency_key are required")
        if amount is not None and amount < 0:
            raise ValueError("amount cannot be negative")
        if on_duplicate not in ("return", "raise"):
            raise ValueError("on_duplicate must be 'return' or 'raise'")
        req = ActionRequest(action_type, idempotency_key, amount, currency, description)

        with self._lock:
            existing = self._get(idempotency_key)
            if existing and existing["status"] == "completed":
                if on_duplicate == "raise":
                    raise DuplicateActionError(
                        f"Already done: {action_type} {idempotency_key}"
                    )
                return existing["result"]
            if existing and existing["status"] == "started":
                raise UncertainActionError(
                    f"'{idempotency_key}' was started but never finished. "
                    "It may already have happened -- check manually, then "
                    "call resolve_uncertain() before any retry."
                )
            self._check_approval(req)
            self._check_daily_limits(req)
            if not self._claim(req, payload=payload):
                existing = self._get(idempotency_key)
                if existing and existing["status"] == "completed":
                    if on_duplicate == "raise":
                        raise DuplicateActionError(f"Already done: {action_type} {idempotency_key}")
                    return existing["result"]
                raise UncertainActionError(f"'{idempotency_key}' was claimed by another process and its outcome is unknown -- check manually, then call resolve_uncertain() before any retry.")

        try:
            result = fn()
        except Exception:
            with self._lock:
                # The effect may or may not have happened (e.g. timeout
                # after the provider processed it): quarantine, do not
                # silently allow an automatic retry.
                self._put(req, "started", payload=payload)
            raise

        with self._lock:
            self._put(req, "completed", result=result, payload=payload)
        return result

    def resolve_uncertain(self, idempotency_key: str, happened: bool,
                          result: Any = None) -> None:
        """After a human checks an uncertain action, record the truth.

        ``happened=True`` marks it completed (never re-runs).
        ``happened=False`` clears it so it may be tried again.
        """
        with self._lock:
            existing = self._get(idempotency_key)
            if not existing:
                raise KeyError(f"Unknown idempotency_key: {idempotency_key}")
            req = ActionRequest(
                existing["action_type"], idempotency_key,
                existing["amount"], existing["currency"],
            )
            if happened:
                self._put(req, "completed", result=result)
            elif self._store is not None:
                self._store.delete(idempotency_key)
            elif self._db is None:
                self._memory.pop(idempotency_key, None)
            else:
                self._db.execute(
                    "DELETE FROM actions WHERE idempotency_key = ?",
                    (idempotency_key,),
                )
                self._db.commit()

    def audit_today(self) -> dict:
        """Today's counts and totals by action type and currency."""
        rows = self._rows_today()
        by_type: Dict[str, int] = {}
        totals: Dict[str, float] = {}
        for row in rows:
            if row["status"] != "completed":
                continue
            by_type[row["action_type"]] = by_type.get(row["action_type"], 0) + 1
            if row["amount"] is not None and row["currency"]:
                cur = row["currency"].upper()
                totals[cur] = round(totals.get(cur, 0.0) + row["amount"], 6)
        return {"day": _today(), "actions_by_type": by_type, "totals_by_currency": totals}

    def close(self) -> None:
        if self._store is not None and hasattr(self._store, "close"):
            self._store.close()
        if self._db is not None:
            self._db.close()
            self._db = None
