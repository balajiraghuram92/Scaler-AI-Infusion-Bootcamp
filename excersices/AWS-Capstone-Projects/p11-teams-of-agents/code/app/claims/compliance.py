"""Compliance check run by the settle node before any money is recorded. It reads the audit trail and the proposal, never LLM text."""

from decimal import Decimal, InvalidOperation
from typing import Any

REQUIRED_NODES = ("intake", "extract", "match_policy", "check_coverage", "calculate_payable", "flag_fraud")


def validate_record(state: dict[str, Any]) -> list[str]:
    """Return the compliance issues. An empty list means the record may settle."""
    issues: list[str] = []
    done = {event["node"] for event in state.get("audit", []) if event.get("kind") == "node_done"}
    missing = [node for node in REQUIRED_NODES if node not in done]
    if missing:
        issues.append(f"stage missing from the audit trail: {missing}")
    proposal = state.get("proposal") or {}
    approval = state.get("approval") or {}
    if not proposal.get("reasons"):
        issues.append("proposal has no reasons")
    if proposal.get("outcome") == "approve":
        if any(str(reason).startswith("FRAUD:") for reason in proposal.get("reasons", [])):
            issues.append("approved despite a fraud flag")
        if approval.get("action") == "overturn":
            issues.append("overturn is not defined for an approval")
        try:
            amount = Decimal(str(proposal.get("amount", "")))
            payer = Decimal(str((state.get("payable") or {}).get("payer_share", "")))
        except InvalidOperation:
            issues.append("approved amount or payer share is not a number")
        else:
            if amount < 0 or amount > payer:
                issues.append("approved amount is outside 0 to the payer share")
    return issues
