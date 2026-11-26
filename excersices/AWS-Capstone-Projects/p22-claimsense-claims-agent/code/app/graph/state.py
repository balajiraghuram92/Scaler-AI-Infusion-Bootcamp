"""Graph state. Plain JSON-safe values only (strings for money), so the checkpointer can store it."""

from typing import Any, TypedDict


class ClaimState(TypedDict, total=False):
    claim_id: str
    owner_id: str                  # claimant: user_id of the request that created the claim (set at intake)
    claim: dict[str, Any]          # ClaimIn dumped with mode="json"
    facts: dict[str, str]          # extracted money facts, e.g. {"parts_covered": "40000.00"}
    clauses: list[dict[str, str]]  # retrieved clauses: clause_id, text
    verdict: dict[str, Any]        # CoverageVerdict dumped
    breakdown: dict[str, str]      # payable steps as strings
    payable: str                   # Decimal as string
    excluded_total: str            # Decimal as string
    fraud_flags: list[str]
    decision: str                  # auto_approve | reject | review
    payload_hash: str              # binds the reviewer's approval to what was shown
    reviewer: dict[str, Any]       # ReviewerAction dumped, set after resume
    status: str
    audit: list[dict[str, Any]]
