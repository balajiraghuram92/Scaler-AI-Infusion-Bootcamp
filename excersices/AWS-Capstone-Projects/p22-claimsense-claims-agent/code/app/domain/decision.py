"""Decision routing and the payload hash that binds a reviewer's approval to what they saw."""

import hashlib
import json
from decimal import Decimal

AUTO_APPROVE = "auto_approve"
REJECT = "reject"
REVIEW = "review"


def choose_decision(
    *,
    verdict: str,
    payable: Decimal,
    excluded_total: Decimal,
    fraud_flags: list[str],
    auto_limit: Decimal,
) -> str:
    """Auto-approve only when every check is clean. Any rejection goes to a human."""
    if verdict == "not_covered":
        return REJECT
    if verdict != "covered":
        return REVIEW
    if fraud_flags or excluded_total > 0 or payable > auto_limit:
        return REVIEW
    return AUTO_APPROVE


def decision_hash(
    *,
    claim_id: str,
    decision: str,
    payable: str,
    fraud_flags: list[str],
    clause_ids: list[str],
    queue: str = "",
) -> str:
    """Canonical SHA-256 over what the reviewer sees. Sorted keys and lists keep it stable.

    queue is the motor queue (ADJUSTER_REVIEW or SIU_INVESTIGATION). Binding it stops a reviewer approving an SIU
    claim as if it were an adjuster claim. The general path passes no queue, so its hash has queue "".
    """
    body = {
        "claim_id": claim_id,
        "decision": decision,
        "payable": payable,
        "fraud_flags": sorted(fraud_flags),
        "clause_ids": sorted(clause_ids),
        "queue": queue,
    }
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
