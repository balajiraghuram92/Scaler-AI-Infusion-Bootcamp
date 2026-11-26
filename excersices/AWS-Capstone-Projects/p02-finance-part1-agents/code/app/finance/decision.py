"""Buy / Hold / Sell rules as plain Python. The model never chooses the stance (ADR-003)."""

from decimal import Decimal

from app.finance.schemas import Stance

THRESHOLDS: dict[str, Decimal] = {
    "roe_buy_min": Decimal("0.10"),
    "gross_margin_buy_min": Decimal("0.30"),
    "debt_to_equity_buy_max": Decimal("1.0"),
    "current_ratio_buy_min": Decimal("1.2"),
    "debt_to_equity_sell_above": Decimal("1.5"),
    "current_ratio_sell_below": Decimal("1.0"),
}


def stance_from_ratios(ratios: dict[str, Decimal]) -> Stance:
    """Return BUY, HOLD or SELL for the latest-year ratios.

    Red flags come first: SELL if ROE is below 0, debt to equity is above 1.5,
    or current ratio is below 1.0 (sell tests are strict). BUY needs all four
    buy tests, each inclusive at its boundary. Anything else is HOLD.
    """
    t = THRESHOLDS
    if (
        ratios["roe"] < 0
        or ratios["debt_to_equity"] > t["debt_to_equity_sell_above"]
        or ratios["current_ratio"] < t["current_ratio_sell_below"]
    ):
        return "SELL"
    if (
        ratios["roe"] >= t["roe_buy_min"]
        and ratios["gross_margin"] >= t["gross_margin_buy_min"]
        and ratios["debt_to_equity"] <= t["debt_to_equity_buy_max"]
        and ratios["current_ratio"] >= t["current_ratio_buy_min"]
    ):
        return "BUY"
    return "HOLD"
