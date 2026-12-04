
import json
import sqlite3

from pathlib import Path
from contextlib import contextmanager


class AuditDatabase:

    def __init__(self, path=None):

        if path is None:
            path = (
                Path(__file__).resolve().parents[2]
                / "data"
                / "verivox.db"
            )

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize()

    @contextmanager
    def connection(self):

        conn = sqlite3.connect(
            self.path,
            timeout=30
        )

        conn.row_factory = sqlite3.Row

        try:

            conn.execute(
                "PRAGMA foreign_keys = ON"
            )

            yield conn

            conn.commit()

        except Exception:

            conn.rollback()

            raise

        finally:

            conn.close()

    def initialize(self):

        with self.connection() as conn:

            conn.execute(
                "PRAGMA journal_mode = WAL"
            )

            conn.executescript("""
                CREATE TABLE IF NOT EXISTS accounts (
                    call_id TEXT PRIMARY KEY,
                    outstanding_paise INTEGER NOT NULL,
                    max_discount_paise INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS call_states (
                    call_id TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS processed_events (
                    event_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    result_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL,
                    call_id TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    processed_at TEXT NOT NULL,
                    result_json TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_audit_call
                ON audit_logs(call_id);

                CREATE INDEX IF NOT EXISTS idx_audit_decision
                ON audit_logs(decision);
            """)

    def save_account(self, call_id, account):

        with self.connection() as conn:

            conn.execute("""
                INSERT INTO accounts (
                    call_id,
                    outstanding_paise,
                    max_discount_paise
                )
                VALUES (?, ?, ?)
            """, (
                call_id,
                account.outstanding_paise,
                account.max_discount_paise
            ))

    def save_result(
        self,
        event,
        payload,
        result,
        state=None,
        remember_event=True
    ):

        result_json = result.model_dump_json()

        with self.connection() as conn:

            if remember_event:

                conn.execute("""
                    INSERT INTO processed_events (
                        event_id,
                        payload_json,
                        result_json
                    )
                    VALUES (?, ?, ?)
                """, (
                    event.event_id,
                    json.dumps(payload),
                    result_json
                ))

            if state is not None:

                state_data = {
                    "call_id": state.call_id,
                    "status": state.status.value,
                    "identity_verified":
                        state.identity_verified,
                    "last_sequence":
                        state.last_sequence,
                    "last_timestamp": (
                        state.last_timestamp.isoformat()
                        if state.last_timestamp
                        else None
                    )
                }

                conn.execute("""
                    INSERT INTO call_states (
                        call_id,
                        state_json
                    )
                    VALUES (?, ?)
                    ON CONFLICT(call_id)
                    DO UPDATE SET
                        state_json = excluded.state_json
                """, (
                    state.call_id,
                    json.dumps(state_data)
                ))

            conn.execute("""
                INSERT INTO audit_logs (
                    event_id,
                    call_id,
                    decision,
                    processed_at,
                    result_json
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                event.event_id,
                event.call_id,
                result.decision.value,
                result.processed_at.isoformat(),
                result_json
            ))

    def load_accounts(self):

        with self.connection() as conn:

            return [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM accounts"
                ).fetchall()
            ]

    def load_states(self):

        with self.connection() as conn:

            rows = conn.execute(
                "SELECT state_json FROM call_states"
            ).fetchall()

            return [
                json.loads(row["state_json"])
                for row in rows
            ]

    def load_processed_events(self):

        with self.connection() as conn:

            return [
                dict(row)
                for row in conn.execute("""
                    SELECT * FROM processed_events
                """).fetchall()
            ]

    def get_audit_logs(self, call_id=None):

        with self.connection() as conn:

            if call_id is None:

                rows = conn.execute("""
                    SELECT result_json
                    FROM audit_logs
                    ORDER BY id
                """).fetchall()

            else:

                rows = conn.execute("""
                    SELECT result_json
                    FROM audit_logs
                    WHERE call_id = ?
                    ORDER BY id
                """, (call_id,)).fetchall()

            return [
                json.loads(row["result_json"])
                for row in rows
            ]

    def get_statistics(self):

        with self.connection() as conn:

            rows = conn.execute("""
                SELECT decision, COUNT(*) AS count
                FROM audit_logs
                GROUP BY decision
            """).fetchall()

            stats = {
                "allow": 0,
                "review": 0,
                "block": 0
            }

            for row in rows:

                stats[row["decision"]] = row["count"]

            stats["total"] = sum(stats.values())

            return stats
