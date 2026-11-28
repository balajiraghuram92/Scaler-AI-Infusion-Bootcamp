"""Trend detector from the site's plan-then-execute example: a 20-day moving average, today against five days ago.

Plain Decimal arithmetic, no LLM and no network. The caller passes closing prices, oldest first.
"""

from decimal import ROUND_HALF_EVEN, Decimal

TREND_WINDOW = 20      # days in each moving average (site)
LOOKBACK_DAYS = 5      # how far back to compare: five trading days (site: iloc[-6] against iloc[-1])
AVERAGE_PLACES = Decimal("0.01")


def _check_prices(prices: list[Decimal]) -> None:
    for price in prices:
        if not isinstance(price, Decimal):
            raise ValueError("prices must be Decimal, so the averages stay exact")
        if price <= 0:
            raise ValueError("prices must be above zero")


def moving_average(prices: list[Decimal], window: int = TREND_WINDOW) -> list[Decimal]:
    """Simple moving average, one value for each position that has `window` prices up to it."""
    if window < 1:
        raise ValueError("window must be at least 1")
    _check_prices(prices)
    if len(prices) < window:
        raise ValueError(f"need at least {window} prices, got {len(prices)}")
    return [
        (sum(prices[end - window:end], Decimal(0)) / window).quantize(AVERAGE_PLACES, rounding=ROUND_HALF_EVEN)
        for end in range(window, len(prices) + 1)
    ]


def trend_label(prices: list[Decimal], window: int = TREND_WINDOW, lookback: int = LOOKBACK_DAYS) -> str:
    """'Uptrend' when today's average is above the average `lookback` days ago, otherwise 'Downtrend'.

    The site's rule uses a strict '>', so an unchanged average is a Downtrend. Keep that in mind when you
    read a flat series.
    """
    if lookback < 1:
        raise ValueError("lookback must be at least 1")
    averages = moving_average(prices, window)
    if len(averages) <= lookback:
        raise ValueError(f"need {window + lookback} prices for a {lookback}-day lookback, got {len(prices)}")
    today, earlier = averages[-1], averages[-1 - lookback]
    return "Uptrend" if today > earlier else "Downtrend"
