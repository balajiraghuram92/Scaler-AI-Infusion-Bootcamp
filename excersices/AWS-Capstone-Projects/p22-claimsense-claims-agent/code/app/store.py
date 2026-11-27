"""Claim repository on SQLite (the site's own choice). ":memory:" for tests, a file path for a restart test.

Every read and write filters by user_id, except get_for_reviewer. That is the reviewer's lookup for resume. The API
calls it only after the reviewer role check, and it refuses the claim owner.
"""

import json
import sqlite3
import threading
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    claim TEXT NOT NULL,            -- JSON
    status TEXT NOT NULL,
    decision TEXT,
    payable TEXT
)
"""


class ClaimRepository:
    """Production would be PostgreSQL with the same method names (DESIGN.md section 7)."""

    def __init__(self, path: str = ":memory:") -> None:
        # check_same_thread=False: FastAPI may run handlers on several threads; the lock serialises access.
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(SCHEMA)
        self._conn.commit()
        self._lock = threading.Lock()

    def _row(self, record: sqlite3.Row | None) -> dict[str, Any] | None:
        if record is None:
            return None
        row = dict(record)
        row["claim"] = json.loads(row["claim"])
        return row

    def create(self, *, claim_id: str, user_id: str, claim: dict[str, Any]) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO claims (claim_id, user_id, claim, status, decision, payable) VALUES (?, ?, ?, 'processing', NULL, NULL)",
                (claim_id, user_id, json.dumps(claim)),
            )
            self._conn.commit()

    def get_for_user(self, claim_id: str, user_id: str) -> dict[str, Any] | None:
        """None for another user's claim too, so the API answers 404 and does not leak existence."""
        with self._lock:
            record = self._conn.execute(
                "SELECT * FROM claims WHERE claim_id = ? AND user_id = ?", (claim_id, user_id)
            ).fetchone()
        return self._row(record)

    def get_for_reviewer(self, claim_id: str) -> dict[str, Any] | None:
        """Reviewer-only lookup with no owner filter. Call it after the role check, and refuse the owner."""
        with self._lock:
            record = self._conn.execute("SELECT * FROM claims WHERE claim_id = ?", (claim_id,)).fetchone()
        return self._row(record)

    def list_for_user(self, user_id: str) -> list[dict[str, Any]]:
        with self._lock:
            records = self._conn.execute("SELECT * FROM claims WHERE user_id = ?", (user_id,)).fetchall()
        return [self._row(record) for record in records]

    def begin_resume(self, claim_id: str, user_id: str) -> bool:
        """Atomic awaiting_review -> resuming. A second click gets False, so it cannot resume twice."""
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE claims SET status = 'resuming' WHERE claim_id = ? AND user_id = ? AND status = 'awaiting_review'",
                (claim_id, user_id),
            )
            self._conn.commit()
            return cursor.rowcount == 1

    def update(self, claim_id: str, user_id: str, **fields: Any) -> bool:
        """Return False when the claim is missing or belongs to someone else."""
        if not fields:
            return True
        allowed = {"status", "decision", "payable"}
        if not set(fields) <= allowed:
            raise ValueError(f"cannot update fields: {sorted(set(fields) - allowed)}")
        assignments = ", ".join(f"{name} = ?" for name in fields)
        with self._lock:
            cursor = self._conn.execute(
                f"UPDATE claims SET {assignments} WHERE claim_id = ? AND user_id = ?",
                (*fields.values(), claim_id, user_id),
            )
            self._conn.commit()
            return cursor.rowcount == 1
