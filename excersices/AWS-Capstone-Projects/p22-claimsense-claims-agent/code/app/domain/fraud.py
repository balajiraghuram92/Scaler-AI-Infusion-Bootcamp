"""Deterministic fraud rules. Pure functions, no LLM. Each rule has its own test."""

from datetime import date
from decimal import Decimal

FLAG_NEW_POLICY = "new_policy_claim"
FLAG_BEFORE_START = "incident_before_policy_start"
FLAG_OVER_MEDIAN = "amount_over_median_multiple"
FLAG_DUPLICATE = "duplicate_claim"


def is_new_policy_claim(incident: date, start: date, days: int) -> bool:
    """Incident within `days` after the policy started (day 0 counts)."""
    return 0 <= (incident - start).days <= days


def is_over_median(claimed: Decimal, median: Decimal, multiple: Decimal) -> bool:
    return claimed > median * multiple


def is_duplicate(claim: dict, prior: dict) -> bool:
    """Same policy, same incident date and same amount as an earlier claim by the same user."""
    return (
        prior["policy_id"] == claim["policy_id"]
        and prior["incident_date"] == claim["incident_date"]
        and Decimal(prior["claimed_amount"]) == Decimal(claim["claimed_amount"])
    )


def fraud_flags(
    *,
    claim: dict,
    start: date,
    median: Decimal,
    new_policy_days: int,
    median_multiple: Decimal,
    prior_claims: list[dict],
) -> list[str]:
    """Return the names of the rules that fired. An empty list means none fired."""
    incident = date.fromisoformat(claim["incident_date"])
    claimed = Decimal(claim["claimed_amount"])
    flags: list[str] = []
    if incident < start:
        flags.append(FLAG_BEFORE_START)
    elif is_new_policy_claim(incident, start, new_policy_days):
        flags.append(FLAG_NEW_POLICY)
    if is_over_median(claimed, median, median_multiple):
        flags.append(FLAG_OVER_MEDIAN)
    if any(is_duplicate(claim, prior) for prior in prior_claims):
        flags.append(FLAG_DUPLICATE)
    return flags
