"""Earnings surprise: actual EPS against the consensus forecast, as a percentage (Decimal, plain maths).

Site example: consensus 1.20, reported 1.25, a beat of about 4.2 percent. Here it is 4.17 to two places.
"""

from decimal import ROUND_HALF_EVEN, Decimal

PCT_PLACES = Decimal("0.01")


def surprise_pct(actual: Decimal, consensus: Decimal) -> Decimal:
    """(actual minus consensus) divided by consensus, times 100, rounded to two places. Positive is a beat."""
    if not isinstance(actual, Decimal) or not isinstance(consensus, Decimal):
        raise ValueError("EPS values must be Decimal")
    if consensus <= 0:
        raise ValueError("consensus EPS must be above zero to measure a surprise")
    return ((actual - consensus) / consensus * 100).quantize(PCT_PLACES, rounding=ROUND_HALF_EVEN)


def surprise_label(pct: Decimal) -> str:
    """'beat', 'miss' or 'in line' for a surprise percentage."""
    if pct > 0:
        return "beat"
    if pct < 0:
        return "miss"
    return "in line"
