import os
import unittest

from safeaction_agent import ActionGuard, UncertainActionError
from safeaction_agent.actions import ActionRequest
from safeaction_agent.postgres_store import PostgresActionStore


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn
        self._rows = []

    def execute(self, sql, params=()):
        self.conn.calls.append((sql, params))
        normalized = " ".join(sql.split())
        if normalized.startswith("CREATE TABLE"):
            self._rows = []
        elif "ON CONFLICT (idempotency_key) DO NOTHING" in normalized:
            key = params[0]
            if key in self.conn.rows:
                self._rows = []
            else:
                self.conn.rows[key] = {
                    "action_type": params[1], "amount": params[2],
                    "currency": params[3], "status": "started",
                    "result_json": None, "day": params[5],
                }
                self._rows = [(key,)]
        elif "ON CONFLICT (idempotency_key) DO UPDATE" in normalized:
            self.conn.rows[params[0]] = {
                "action_type": params[1], "amount": params[2],
                "currency": params[3], "status": params[4],
                "result_json": params[5], "day": params[8],
            }
            self._rows = []
        elif normalized.startswith("SELECT idempotency_key"):
            row = self.conn.rows.get(params[0])
            self._rows = [] if row is None else [(
                params[0], row["action_type"], row["amount"], row["currency"],
                row["status"], row["result_json"], row["day"],
            )]
        elif normalized.startswith("SELECT action_type"):
            self._rows = [
                (r["action_type"], r["amount"], r["currency"], r["status"])
                for r in self.conn.rows.values() if r["day"] == params[0]
            ]
        elif normalized.startswith("DELETE"):
            self.conn.rows.pop(params[0], None)
            self._rows = []
        else:  # pragma: no cover - guards against unexpected SQL
            raise AssertionError(normalized)

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)


class FakeConnection:
    def __init__(self):
        self.rows = {}
        self.calls = []
        self.commits = 0

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.commits += 1


class PostgresStoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = FakeConnection()
        self.store = PostgresActionStore(self.conn)
        self.req = ActionRequest("payment", "payment:INV1", 150, "USD")

    def test_migration_sql_created_with_primary_key(self):
        sql = self.conn.calls[0][0]
        self.assertIn("CREATE TABLE IF NOT EXISTS safeaction_actions", sql)
        self.assertIn("idempotency_key TEXT PRIMARY KEY", sql)
        self.assertIn("result_hash", sql)

    def test_claim_exactly_one_winner(self):
        self.assertTrue(self.store.claim(self.req))
        self.assertFalse(self.store.claim(self.req))
        claim_sql = [c[0] for c in self.conn.calls if "DO NOTHING" in c[0]][0]
        self.assertIn("RETURNING idempotency_key", claim_sql)

    def test_put_get_rows_delete(self):
        self.store.put(self.req, "completed", result="paid")
        row = self.store.get("payment:INV1")
        self.assertEqual(row["status"], "completed")
        self.assertEqual(row["result"], "paid")
        self.assertEqual(len(self.store.rows_today()), 1)
        self.store.delete("payment:INV1")
        self.assertIsNone(self.store.get("payment:INV1"))

    def test_invalid_table_name_rejected(self):
        with self.assertRaises(ValueError):
            PostgresActionStore(FakeConnection(), table="x; DROP TABLE y")

    def test_action_guard_parity_duplicate_and_uncertain(self):
        guard = ActionGuard(store=self.store)
        calls = []
        result = guard.execute(
            "payment", "payment:INV1",
            lambda: calls.append(1) or "paid", amount=150, currency="USD",
        )
        self.assertEqual(result, "paid")
        replay = guard.execute(
            "payment", "payment:INV1",
            lambda: calls.append(2) or "again", amount=150, currency="USD",
        )
        self.assertEqual(replay, "paid")
        self.assertEqual(calls, [1])
        self.assertEqual(guard.audit_today()["totals_by_currency"], {"USD": 150})

        def boom():
            raise RuntimeError("timeout after provider processed it")

        with self.assertRaises(RuntimeError):
            guard.execute("payment", "payment:INV2", boom, amount=10, currency="USD")
        with self.assertRaises(UncertainActionError):
            guard.execute("payment", "payment:INV2", lambda: "retry")
        guard.resolve_uncertain("payment:INV2", happened=False)
        self.assertEqual(
            guard.execute("payment", "payment:INV2", lambda: "ok"), "ok"
        )

    def test_store_and_store_path_are_mutually_exclusive(self):
        with self.assertRaises(ValueError):
            ActionGuard(store_path="x.db", store=self.store)


@unittest.skipUnless(
    os.environ.get("SAFEACTION_TEST_POSTGRES_DSN"),
    "set SAFEACTION_TEST_POSTGRES_DSN to a disposable Postgres to run",
)
class DisposablePostgresTests(unittest.TestCase):
    def test_concurrent_claims_one_winner(self):
        dsn = os.environ["SAFEACTION_TEST_POSTGRES_DSN"]
        store_a = PostgresActionStore(dsn, table="safeaction_test_actions")
        store_b = PostgresActionStore(dsn, table="safeaction_test_actions")
        req = ActionRequest("payment", "payment:disposable-test", 1, "USD")
        store_a.delete(req.idempotency_key)
        self.assertTrue(store_a.claim(req))
        self.assertFalse(store_b.claim(req))
        store_a.delete(req.idempotency_key)
        store_a.close()
        store_b.close()


if __name__ == "__main__":
    unittest.main()
