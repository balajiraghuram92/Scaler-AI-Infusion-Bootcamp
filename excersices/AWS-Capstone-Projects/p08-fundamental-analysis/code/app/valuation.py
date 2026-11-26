"""Valuation maths. Market values in USD millions. Multiples rounded to 2 dp."""

from decimal import Decimal

from app.ratios import MULTIPLE_PLACES, divide, round_to


def market_cap(share_price: Decimal, shares_millions: Decimal) -> Decimal:
    return share_price * shares_millions


def enterprise_value(cap: Decimal, total_debt: Decimal, cash: Decimal) -> Decimal:
    return cap + total_debt - cash


def multiple(numerator: Decimal, denominator: Decimal, label: str) -> Decimal:
    """Generic multiple, e.g. P/E = share price / EPS. Raises if the denominator is not positive."""
    return round_to(divide(numerator, denominator, label), MULTIPLE_PLACES)


def fcf_yield(free_cash_flow: Decimal, cap: Decimal) -> Decimal:
    return divide(free_cash_flow, cap, "market cap")
