"""Ratios in plain Python with Decimal. Each function returns None when the inputs cannot give an honest answer."""
from decimal import ROUND_HALF_UP, Decimal

ONE_DP = Decimal("0.1")
MILLION = Decimal(1_000_000)


def _round1(value: Decimal) -> Decimal:
    return value.quantize(ONE_DP, rounding=ROUND_HALF_UP)


def pct(part: Decimal | None, whole: Decimal | None) -> Decimal | None:
    """part divided by whole, as a percentage to one decimal place. None when either is unknown or whole is zero."""
    if part is None or not whole:
        return None
    return _round1(part / whole * 100)


def growth_pct(current: Decimal | None, prior: Decimal | None) -> Decimal | None:
    """Change from the prior year, as a percentage. None when the prior year is unknown or zero."""
    if current is None or not prior:
        return None
    return _round1((current / prior - 1) * 100)


def pe_ratio(price: Decimal | None, eps: Decimal | None) -> Decimal | None:
    """Price divided by earnings per share. Only for positive earnings: a loss makes P/E meaningless, so it is None."""
    if price is None or eps is None or eps <= 0:
        return None
    return _round1(price / eps)


def to_millions(dollars: Decimal | None) -> Decimal | None:
    """Plain dollars to $ millions, one decimal place."""
    if dollars is None:
        return None
    return _round1(dollars / MILLION)
