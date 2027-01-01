"""Postgres idempotency store for ``ActionGuard``.

The driver is an optional dependency only: pass any DB-API 2.0 connection
(e.g. from ``psycopg``) or a DSN string and ``psycopg`` is imported lazily::

    from safeaction_agent import ActionGuard
    from safeaction_agent.postgres_store import PostgresActionStore

    guard = ActionGuard(store=PostgresActionStore(dsn))

Migration SQL (also run automatically with ``create_table=True``)::

    CREATE TABLE IF NOT EXISTS safeaction_actions (
        idempotency_key TEXT PRIMARY KEY,
        action_type TEXT NOT NULL,
        amount DOUBLE PRECISION,
        currency TEXT,
        status TEXT NOT NULL,
        result_json TEXT,
        result_hash TEXT,
        payload_hash TEXT,
        day TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    );

Claiming is transactional: ``INSERT ... ON CONFLICT DO NOTHING RETURNING``
means concurrent claims for the same key produce exactly one winner; the
loser sees the existing row (completed -> replay, started -> uncertain).

Disposable-Postgres tests: set ``SAFEACTION_TEST_POSTGRES_DSN`` to a throwaway
database DSN and run ``python -m unittest discover -s tests -v``; without it
the mocked-connection SQL tests still run.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any, Optional

from .actions import ActionRequest

__all__ = ["PostgresActionStore", "MIGRATION_SQL"]

_TABLE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

MIGRATION_SQL = """CREATE TABLE IF NOT EXISTS {table} (
    idempotency_key TEXT PRIMARY KEY,
    action_type TEXT NOT NULL,
    amount DOUBLE PRECISION,
    currency TEXT,
    status TEXT NOT NULL,
    result_json TEXT,
    result_hash TEXT,
    payload_hash TEXT,
    day TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
)"""


def _hash(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


class PostgresActionStore:
    """ActionGuard store backend backed by Postgres."""

    def __init__(self, connection_or_dsn: Any, table: str = "safeaction_actions",
                 create_table: bool = True) -> None:
        if not _TABLE_RE.match(table):
            raise ValueError(f"Invalid table name: {table!r}")
        self.table = table
        if isinstance(connection_or_dsn, str):
            try:
                import psycopg
            except ImportError as exc:
                raise ImportError(
                    "PostgresActionStore with a DSN needs the optional "
                    "'psycopg' driver: pip install 'psycopg[binary]' -- or "
                    "pass an existing DB-API connection."
                ) from exc
            self._conn = psycopg.connect(connection_or_dsn)
            self._owns_connection = True
        else:
            self._conn = connection_or_dsn
            self._owns_connection = False
        if create_table:
            self._execute(MIGRATION_SQL.format(table=self.table))

    # -- low level -----------------------------------------------------
    def _execute(self, sql: str, params: tuple = ()):
        cur = self._conn.cursor()
        cur.execute(sql, params)
        return cur

    def _commit(self) -> None:
        commit = getattr(self._conn, "commit", None)
        if commit is not None:
            commit()

    # -- store interface used by ActionGuard ---------------------------
    def get(self, key: str) -> Optional[dict]:
        cur = self._execute(
            f"SELECT idempotency_key, action_type, amount, currency, status,"
            f" result_json, day FROM {self.table} WHERE idempotency_key = %s",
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

    def claim(self, req: ActionRequest, payload: Any = None) -> bool:
        """Atomically claim ``req`` as started; True iff this caller won."""
        cur = self._execute(
            f"INSERT INTO {self.table} (idempotency_key, action_type, amount,"
            f" currency, status, result_json, result_hash, payload_hash, day)"
            f" VALUES (%s, %s, %s, %s, 'started', NULL, NULL, %s, %s)"
            f" ON CONFLICT (idempotency_key) DO NOTHING"
            f" RETURNING idempotency_key",
            (req.idempotency_key, req.action_type, req.amount, req.currency,
             _hash(payload) if payload is not None else None, _today()),
        )
        won = cur.fetchone() is not None
        self._commit()
        return won

    def put(self, req: ActionRequest, status: str, result: Any = None,
            payload: Any = None) -> None:
        self._execute(
            f"INSERT INTO {self.table} (idempotency_key, action_type, amount,"
            f" currency, status, result_json, result_hash, payload_hash, day)"
            f" VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
            f" ON CONFLICT (idempotency_key) DO UPDATE SET"
            f" status = EXCLUDED.status, result_json = EXCLUDED.result_json,"
            f" result_hash = EXCLUDED.result_hash, updated_at = now()",
            (req.idempotency_key, req.action_type, req.amount, req.currency,
             status,
             json.dumps(result, default=str) if result is not None else None,
             _hash(result) if result is not None else None,
             _hash(payload) if payload is not None else None, _today()),
        )
        self._commit()

    def rows_today(self) -> list:
        cur = self._execute(
            f"SELECT action_type, amount, currency, status FROM {self.table}"
            f" WHERE day = %s",
            (_today(),),
        )
        return [
            {"action_type": r[0], "amount": r[1], "currency": r[2], "status": r[3]}
            for r in cur.fetchall()
        ]

    def delete(self, key: str) -> None:
        self._execute(
            f"DELETE FROM {self.table} WHERE idempotency_key = %s", (key,)
        )
        self._commit()

    def close(self) -> None:
        if self._owns_connection:
            self._conn.close()
