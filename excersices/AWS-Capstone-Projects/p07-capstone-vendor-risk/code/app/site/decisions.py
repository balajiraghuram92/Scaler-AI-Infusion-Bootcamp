"""Restart-safe decisions (site brief M5). The pending review and the decision are stored in SQLite (stdlib).

A decision is checked against the stored assessment, not against anything held in memory, so it still works after a
restart. The check is the same as gate.py's (ADR-002): not the requester, a configured reviewer, the same hash, and
never "approved" for a BLOCKED review. The status update runs only while the row is still pending, so a decision is
recorded once even if two requests race.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
from datetime import UTC, datetime

from app.site.types import Assessment

SCHEMA = """CREATE TABLE IF NOT EXISTS decisions (
    review_id TEXT PRIMARY KEY, requester_id TEXT NOT NULL, payload_hash TEXT NOT NULL,
    assessment_json TEXT NOT NULL, status TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
    reviewer_id TEXT, decided_at TEXT)"""


def payload_hash(assessment: Assessment) -> str:
    """SHA-256 over the outcome, the tier and each clause's verdict and cited sources. Timestamps are not included."""
    body = {
        "vendor_id": assessment.vendor_id, "tier": assessment.tier, "outcome": assessment.outcome,
        "results": [(r.clause, r.verdict, sorted(f.source_id for f in r.facts)) for r in assessment.results],
    }
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class DecisionStore:
    def __init__(self, path: str) -> None:
        self._path = path
        with self._connect() as conn:
            conn.execute(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path)

    def save_pending(self, review_id: str, requester_id: str, assessment: Assessment) -> str:
        digest = payload_hash(assessment)
        with self._connect() as conn:
            try:
                conn.execute(
                    "INSERT INTO decisions (review_id, requester_id, payload_hash, assessment_json, status) "
                    "VALUES (?, ?, ?, ?, 'pending')",
                    (review_id, requester_id, digest, assessment.model_dump_json()),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("review id already exists") from exc
        return digest

    def get(self, review_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT requester_id, payload_hash, assessment_json, status, reviewer_id, decided_at "
                "FROM decisions WHERE review_id = ?", (review_id,)).fetchone()
        if row is None:
            return None
        keys = ("requester_id", "payload_hash", "assessment_json", "status", "reviewer_id", "decided_at")
        return dict(zip(keys, row, strict=True))

    def decide(self, review_id: str, *, reviewer_id: str, decision: str, payload_hash_given: str,
               reviewers: frozenset[str]) -> dict:
        row = self.get(review_id)
        if row is None:
            raise ValueError("review not found")
        if decision not in ("approved", "rejected"):
            raise ValueError("decision must be 'approved' or 'rejected'")
        if row["status"] != "pending":
            raise ValueError(f"review is already {row['status']}")
        if reviewer_id == row["requester_id"]:
            raise ValueError("the requester cannot decide their own review")
        if reviewer_id not in reviewers:
            raise ValueError("only a configured reviewer can decide a review")
        assessment = Assessment.model_validate_json(row["assessment_json"])
        if not hmac.compare_digest(payload_hash_given.encode("utf-8"), payload_hash(assessment).encode("utf-8")):
            raise ValueError("payload hash does not match the stored review; decide on the content that was shown")
        if assessment.outcome == "BLOCKED" and decision == "approved":
            raise ValueError("a BLOCKED review cannot be approved")
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE decisions SET status = ?, reviewer_id = ?, decided_at = ? "
                "WHERE review_id = ? AND status = 'pending'",
                (decision, reviewer_id, datetime.now(UTC).isoformat(), review_id),
            )
        if cursor.rowcount != 1:
            raise ValueError("review was decided by another request")
        return self.get(review_id) or {}
