"""Quality score: four components, each clamped to 0..1, equal weight, reported as 0..100 (one decimal).

Thresholds are teaching values. Change them only with a test that shows the new value.
"""

from decimal import ROUND_HALF_EVEN, Decimal

ROE_FULL = Decimal("0.20")  # ROE of 20% or more scores the full component
LEVERAGE_ZERO = Decimal("2")  # debt / equity of 2.0 or more scores zero
COVER_FULL = Decimal("10")  # interest cover of 10x or more scores the full component
SCORE_PLACES = Decimal("0.1")
ZERO = Decimal(0)
ONE = Decimal(1)


def _clamp01(value: Decimal) -> Decimal:
    return min(max(value, ZERO), ONE)


def component_scores(
    roe: Decimal,
    debt_to_equity: Decimal,
    interest_cover: Decimal,
    fcf_conversion: Decimal,
) -> dict[str, Decimal]:
    return {
        "roe": _clamp01(roe / ROE_FULL),
        "leverage": _clamp01(ONE - debt_to_equity / LEVERAGE_ZERO),
        "interest_cover": _clamp01(interest_cover / COVER_FULL),
        "cash_conversion": _clamp01(fcf_conversion),
    }


def quality_score(
    roe: Decimal,
    debt_to_equity: Decimal,
    interest_cover: Decimal,
    fcf_conversion: Decimal,
) -> Decimal:
    parts = component_scores(roe, debt_to_equity, interest_cover, fcf_conversion)
    average = sum(parts.values(), ZERO) / len(parts)
    return (average * 100).quantize(SCORE_PLACES, rounding=ROUND_HALF_EVEN)
