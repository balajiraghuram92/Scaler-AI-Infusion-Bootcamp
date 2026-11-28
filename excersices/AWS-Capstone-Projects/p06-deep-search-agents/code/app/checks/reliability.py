"""Weighted source reliability (course Module 5): 0.45 authority + 0.25 freshness + 0.15 identity + 0.15 completeness.
It is reported per source in evidence.json. Verdicts still use tiers and the noisy-OR over origins (ADR-002), so this
number never changes a verdict. Authority is the tier's reliability from checks/verdicts.py (the course uses a table by
source type; we use tiers, see DESIGN section 4)."""
from app.checks.verdicts import RELIABILITY

WEIGHTS = (0.45, 0.25, 0.15, 0.15)  # authority, freshness, identity, completeness


def completeness(has_date: bool, has_quote: bool) -> float:
    """Half for a publication date, half for a quote we could ground."""
    return 0.5 * has_date + 0.5 * has_quote


def weighted_reliability(tier: int, freshness_score: float, identity: float, complete: float) -> float:
    w_authority, w_freshness, w_identity, w_complete = WEIGHTS
    return round(
        w_authority * RELIABILITY[tier] + w_freshness * freshness_score + w_identity * identity + w_complete * complete,
        3,
    )
