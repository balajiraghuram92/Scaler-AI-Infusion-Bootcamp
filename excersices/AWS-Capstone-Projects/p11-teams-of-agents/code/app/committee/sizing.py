"""PM sizing (site 8.x): the position size is Decimal arithmetic on conviction and the risk limits, never model output.

Rules: size = requested x conviction; halved when volatility is above the ceiling; capped at the lower of the
single-name cap and the headroom left under the total-exposure cap; rounded down to 0.1 percent so the size never
exceeds what was computed.
"""

from decimal import ROUND_DOWN, Decimal

from app.committee.risk import DEFAULT_LIMITS, RiskLimits

STEP = Decimal("0.1")


def cap_for(limits: RiskLimits, current_exposure_pct: Decimal) -> Decimal:
    """The most a new position may be: the single-name cap, or what the book has left, whichever is smaller."""
    headroom = max(Decimal("0"), limits.max_total_exposure_pct - current_exposure_pct)
    return min(limits.max_position_pct, headroom)


def size_position(conviction: Decimal, requested_pct: Decimal, volatility_pct: Decimal,
                  limits: RiskLimits = DEFAULT_LIMITS, current_exposure_pct: Decimal = Decimal("0")) -> Decimal:
    if not Decimal("0") <= conviction <= Decimal("1"):
        raise ValueError("conviction must be between 0 and 1")
    if requested_pct < 0 or volatility_pct < 0 or current_exposure_pct < 0:
        raise ValueError("requested size, volatility and current exposure cannot be negative")
    size = requested_pct * conviction
    if volatility_pct > limits.max_volatility_pct:
        size = size / 2
    size = min(size, cap_for(limits, current_exposure_pct))
    return size.quantize(STEP, rounding=ROUND_DOWN)
