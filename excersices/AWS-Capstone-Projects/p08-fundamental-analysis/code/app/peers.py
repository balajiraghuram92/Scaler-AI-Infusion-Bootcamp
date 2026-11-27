"""Weighted peer premium (site section 4.4). Python only: the LLM relays the number, it never recomputes it.

Premium = company multiple / peer multiple - 1, in percent. Positive means the company costs more than its peers.
A multiple missing on either side is skipped, and the weights of the rest are rescaled to sum to 1.
Each premium is capped at +/-100% before weighting (our choice, site section 4.4): one extreme P/B
(+242.7% on the site's Apple sample) cannot decide the verdict alone.
"""

from decimal import Decimal

from app.ratios import PERCENT_PLACES, divide, round_to
from app.schemas import MissingInputError

WEIGHTS: dict[str, Decimal] = {
    "forward_pe": Decimal("0.30"),  # what professional investors look at most
    "ev_ebitda": Decimal("0.25"),  # comparable across different debt levels
    "pe": Decimal("0.20"),  # reported profits, not forecasts
    "ps": Decimal("0.15"),  # still works when profits are small
    "pb": Decimal("0.10"),  # says little for brand- and software-heavy companies
}
PREMIUM_CAP = Decimal("100")


def premium_pct(subject: Decimal, peer: Decimal, label: str) -> Decimal:
    """Unrounded premium in percent. A zero or negative peer multiple is refused, not divided."""
    return (divide(subject, peer, f"peer {label}") - 1) * 100


def weighted_premium(
    subject: dict[str, Decimal], peers: dict[str, Decimal]
) -> tuple[Decimal, dict[str, Decimal]]:
    """Return (weighted premium in percent, premium per multiple used). Both rounded to 1 dp."""
    premiums = {key: premium_pct(subject[key], peers[key], key) for key in WEIGHTS if key in subject and key in peers}
    if not premiums:
        raise MissingInputError("no multiple is available for both the company and its peers")
    used = sum((WEIGHTS[key] for key in premiums), Decimal(0))
    capped = {key: max(-PREMIUM_CAP, min(PREMIUM_CAP, value)) for key, value in premiums.items()}
    total = sum((WEIGHTS[key] * value for key, value in capped.items()), Decimal(0))
    breakdown = {key: round_to(value, PERCENT_PLACES) for key, value in premiums.items()}
    return round_to(total / used, PERCENT_PLACES), breakdown
