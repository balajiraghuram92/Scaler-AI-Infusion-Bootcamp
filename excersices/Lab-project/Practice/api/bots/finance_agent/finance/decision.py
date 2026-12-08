"""Buy / Hold / Sell rules as plain Python. The model never chooses the stance (ADR-003)."""

from decimal import Decimal

from bots.finance_agent.finance.schemas import Stance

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


def watchlist(ratios: dict[str, Decimal]) -> list[str]:
    """Three tripwires for the memo (Lab 2F): each metric's current value next to the line that would change the stance.

    Built from THRESHOLDS in code, so the watchlist cannot drift from the stance rules.
    """
    t = THRESHOLDS
    return [
        f"current_ratio {ratios['current_ratio']}: SELL below {t['current_ratio_sell_below']}; "
        f"BUY needs {t['current_ratio_buy_min']} or more",
        f"debt_to_equity {ratios['debt_to_equity']}: SELL above {t['debt_to_equity_sell_above']}; "
        f"BUY needs {t['debt_to_equity_buy_max']} or less",
        f"roe {ratios['roe']}: SELL below 0; BUY needs {t['roe_buy_min']} or more",
    ]
