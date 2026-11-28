"""Technical analyst seat (site Section 8.1): indicators computed in code from a price list, then a fixed tilt rule.

Not wired into the committee graph yet (code/README.md, open items). The fundamentals seat reuses app/health/bands.py.
"""

import math


def sma(closes: list[float], window: int) -> float | None:
    if len(closes) < window:
        return None  # a short history gives no average, not a fake one
    return sum(closes[-window:]) / window


def rsi(closes: list[float], window: int = 14) -> float | None:
    """Simple-average RSI over the last `window` daily changes, 0 to 100."""
    if len(closes) < window + 1:
        return None
    pairs = list(zip(closes[-window - 1:-1], closes[-window:]))
    changes = [after - before for before, after in pairs]
    gains = sum(c for c in changes if c > 0) / window
    losses = -sum(c for c in changes if c < 0) / window
    if losses == 0:
        return 100.0 if gains > 0 else 50.0  # flat prices read as neutral
    return 100.0 - 100.0 / (1.0 + gains / losses)


def annual_volatility(closes: list[float], window: int = 30) -> float | None:
    """Sample standard deviation of the last `window` daily returns, times the square root of 252 trading days."""
    if len(closes) < window + 1:
        return None
    pairs = list(zip(closes[-window - 1:-1], closes[-window:]))
    returns = [after / before - 1.0 for before, after in pairs]
    mean = sum(returns) / window
    variance = sum((r - mean) ** 2 for r in returns) / (window - 1)
    return math.sqrt(variance) * math.sqrt(252)


def technical_tilt(closes: list[float]) -> dict[str, object]:
    """BULLISH when the price is above SMA50 and SMA50 is above SMA200; BEARISH when neither holds; else NEUTRAL."""
    s50, s200 = sma(closes, 50), sma(closes, 200)
    if s50 is None or s200 is None:
        tilt = "NEUTRAL"
    else:
        up = (closes[-1] > s50) + (s50 > s200)
        tilt = "BULLISH" if up == 2 else "BEARISH" if up == 0 else "NEUTRAL"
    return {"tilt": tilt, "sma_50": s50, "sma_200": s200, "rsi_14": rsi(closes), "vol_30d": annual_volatility(closes)}
