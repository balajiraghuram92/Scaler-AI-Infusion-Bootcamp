"""Human approval gate. A reviewer signs off one specific review.

- The reviewer must not be the requester.
- The payload hash must match the review's findings, checks and risk, so the reviewer decides on the content they saw.
- A decision is recorded once. Timestamps are not hashed, so a graph re-run cannot change the hash.
"""

import hashlib
import hmac
import json

from app.schemas import RiskReview


def payload_hash_of(review: RiskReview) -> str:
    """SHA-256 of the canonical JSON of findings, checks and risk_level. Lists are sorted so the order is stable."""
    findings = sorted((f.model_dump(mode="json") for f in review.findings), key=lambda d: d["requirement_id"])
    checks = sorted((c.model_dump(mode="json") for c in review.checks), key=lambda d: d["check_id"])
    body = {"findings": findings, "checks": checks, "risk_level": review.risk_level}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def decide(review: RiskReview, *, reviewer_id: str, decision: str, payload_hash: str) -> RiskReview:
    """Record a human decision, or refuse it with a ValueError whose message a reviewer can read."""
    if decision not in ("approved", "rejected"):
        raise ValueError("decision must be 'approved' or 'rejected'")
    if not review.needs_human_approval:
        raise ValueError("this review does not need a human decision")
    if review.approval_status != "pending":
        raise ValueError(f"review is already {review.approval_status}")
    if not reviewer_id:
        raise ValueError("a reviewer id is required")
    if reviewer_id == review.user_id:
        raise ValueError("the requester cannot approve or reject their own review")
    if review.outcome == "BLOCKED" and decision == "approved":
        raise ValueError("a BLOCKED review cannot be approved")  # site brief rule, enforced here too (ADR-005)
    expected = payload_hash_of(review)
    if not hmac.compare_digest(payload_hash.encode("utf-8"), expected.encode("utf-8")):
        raise ValueError("payload hash does not match this review; decide on the content that was shown")
    return review.model_copy(update={"approval_status": decision, "reviewer_id": reviewer_id})
