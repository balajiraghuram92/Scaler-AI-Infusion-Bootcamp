"""Graph state for ClaimSense claims processing pipeline."""

import operator
from typing import Annotated, Any, TypedDict


class ClaimState(TypedDict, total=False):
    message: str
    reply: str
    claim_id: str
    owner_id: str
    policy_id: str
    incident_date: str
    claimed_amount: str
    parts_amount: str
    labour_amount: str
    vehicle_age_years: int
    raw_description: str
    redacted_description: str
    pii_counts: dict[str, int]
    injection_stripped: list[str]
    verdict: dict[str, Any]
    breakdown: dict[str, str]
    payable: str
    fraud_flags: list[str]
    decision: str
    payload_hash: str
    reviewer_action: dict[str, Any]
    status: str
    audit: Annotated[list[dict[str, Any]], operator.add]
