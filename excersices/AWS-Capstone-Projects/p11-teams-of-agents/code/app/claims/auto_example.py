"""The site's auto worked example (Section 9): Sarah Chen's rear-end claim, invented data, rules in plain Python."""

from datetime import date
from decimal import Decimal
from typing import Any

from app.claims.money import compute_payable

AUTO_FRAUD_THRESHOLD = 40  # above this, the claim goes to investigation (a referral, not a verdict)
AUTO_HIGH_VALUE = Decimal("100000")  # the site's auto gate; the health gates use their own config (ADR-007)


def days_between(earlier: str, later: str) -> int:
    return (date.fromisoformat(later) - date.fromisoformat(earlier)).days


def auto_fraud_score(inception: str, loss: str, prior_claims: int, reported: str) -> dict[str, Any]:
    """Three red flags, three weights: 25 + 20 + 15 = 60 at most."""
    score, flags = 0, []
    if days_between(inception, loss) < 30:
        score += 25
        flags.append("Loss within 30 days of policy start (buy-and-claim pattern)")
    if prior_claims >= 3:
        score += 20
        flags.append(f"{prior_claims} prior claims in 12 months")
    if days_between(loss, reported) > 30:
        score += 15
        flags.append("Reported more than 30 days after the loss")
    return {
        "fraud_score": score,
        "red_flags": flags,
        "fraud_recommendation": "investigate" if score > AUTO_FRAUD_THRESHOLD else "proceed",
    }


def auto_payout(repair_items: list[dict[str, str]], deductible: Decimal, limit: Decimal) -> Decimal:
    """Gross repairs, minus the deductible, capped at the limit, never below zero (the co-pay is zero for auto)."""
    gross = sum((Decimal(item["cost"]) for item in repair_items), Decimal("0"))
    return compute_payable(gross, deductible, Decimal("0"), limit).amount
