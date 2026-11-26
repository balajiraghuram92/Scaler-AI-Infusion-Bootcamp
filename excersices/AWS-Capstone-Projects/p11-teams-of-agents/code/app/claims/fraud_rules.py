"""Fraud rules, run first and without an LLM. Each hit carries a code; the LLM is only asked when no rule hits."""

from dataclasses import dataclass
from decimal import Decimal

from app.claims.schemas import ClaimInput, Policy

EARLY_DAYS = 30
FREQUENT_CLAIMS = 3
HIGH_MULTIPLIER = Decimal("3")


@dataclass(frozen=True)
class RuleHit:
    code: str
    detail: str


def fraud_rule_hits(claim: ClaimInput, policy: Policy, category: str, billed: Decimal) -> list[RuleHit]:
    hits: list[RuleHit] = []
    days = (claim.incident_date - policy.start_date).days
    if 0 <= days < EARLY_DAYS:
        hits.append(RuleHit("EARLY_CLAIM", f"incident {days} days after policy start"))
    if claim.prior_claims_12m >= FREQUENT_CLAIMS:
        hits.append(RuleHit("FREQUENT_CLAIMS", f"{claim.prior_claims_12m} claims in the last 12 months"))
    typical = policy.typical_amount_by_category.get(category)
    if typical is not None and billed > typical * HIGH_MULTIPLIER:
        hits.append(RuleHit("HIGH_VS_TYPICAL", f"billed {billed} is above 3x typical {typical}"))
    return hits
