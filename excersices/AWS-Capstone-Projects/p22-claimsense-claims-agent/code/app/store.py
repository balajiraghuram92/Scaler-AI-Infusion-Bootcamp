"""Claim repository. In-memory here so tests run offline.

Every read and write filters by user_id, except get_for_reviewer. That is the reviewer's lookup for resume. The API
calls it only after the reviewer role check, and it refuses the claim owner.
"""

import threading
from typing import Any


class ClaimRepository:
    """Production would be SQLAlchemy on PostgreSQL with the same method names (DESIGN.md section 7)."""

    def __init__(self) -> None:
        self._rows: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def create(self, *, claim_id: str, user_id: str, claim: dict[str, Any]) -> None:
        with self._lock:
            self._rows[claim_id] = {
                "claim_id": claim_id,
                "user_id": user_id,
                "claim": claim,
                "status": "processing",
                "decision": None,
                "payable": None,
            }

    def get_for_user(self, claim_id: str, user_id: str) -> dict[str, Any] | None:
        """None for another user's claim too, so the API answers 404 and does not leak existence."""
        with self._lock:
            row = self._rows.get(claim_id)
            if row is None or row["user_id"] != user_id:
                return None
            return dict(row)

    def get_for_reviewer(self, claim_id: str) -> dict[str, Any] | None:
        """Reviewer-only lookup with no owner filter. Call it after the role check, and refuse the owner."""
        with self._lock:
            row = self._rows.get(claim_id)
            return dict(row) if row is not None else None

    def list_for_user(self, user_id: str) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(row) for row in self._rows.values() if row["user_id"] == user_id]

    def begin_resume(self, claim_id: str, user_id: str) -> bool:
        """Atomic awaiting_review -> resuming. A second click gets False, so it cannot resume twice."""
        with self._lock:
            row = self._rows.get(claim_id)
            if row is None or row["user_id"] != user_id or row["status"] != "awaiting_review":
                return False
            row["status"] = "resuming"
            return True

    def update(self, claim_id: str, user_id: str, **fields: Any) -> bool:
        """Return False when the claim is missing or belongs to someone else."""
        with self._lock:
            row = self._rows.get(claim_id)
            if row is None or row["user_id"] != user_id:
                return False
            row.update(fields)
            return True
