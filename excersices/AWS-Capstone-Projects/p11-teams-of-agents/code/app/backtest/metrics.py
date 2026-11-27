"""Metrics for a weekly record. Quiet weeks count as 0% returns; dropping them makes Sharpe look better than it is."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Trade:
    decision_date: str  # ISO date the decision was made (as_of)
    exit_date: str      # ISO date the position was closed (one period later)
    ticker: str
    action: str         # BUY or SELL
    size_pct: float     # position size, % of NAV
    entry: float
    exit: float

    @property
    def move(self) -> float:
        """The stock's move, signed by direction: a SELL gains when the price falls."""
        sign = 1.0 if self.action == "BUY" else -1.0
        return sign * (self.exit / self.entry - 1.0)


def net_move(trade: Trade, cost_per_side: float) -> float:
    """The move after costs. A round trip pays the cost twice: once to open, once to close."""
    return trade.move - 2.0 * cost_per_side


def weekly_returns(trades: list[Trade], periods: list[str], cost_per_side: float = 0.0) -> list[float]:
    """One return per exit date, including quiet periods (0.0). `periods` is the list of exit dates in order."""
    totals = {period: 0.0 for period in periods}
    for trade in trades:
        totals[trade.exit_date] += (trade.size_pct / 100.0) * net_move(trade, cost_per_side)
    return [totals[period] for period in periods]


def equity_curve(returns: list[float], start_nav: float = 1_000_000.0) -> list[float]:
    curve = [start_nav]
    for r in returns:
        curve.append(curve[-1] * (1.0 + r))
    return curve


def max_drawdown(curve: list[float]) -> float:
    """The worst fall from a previous peak, as a negative fraction (-0.25 means -25%)."""
    peak, worst = curve[0], 0.0
    for value in curve:
        peak = max(peak, value)
        worst = min(worst, value / peak - 1.0)
    return worst


def sharpe(returns: list[float], periods_per_year: float = 52.0) -> float:
    """Mean over sample standard deviation, scaled to a year. Zero when there is no spread."""
    n = len(returns)
    if n < 2:
        return 0.0
    mean = sum(returns) / n
    sd = math.sqrt(sum((r - mean) ** 2 for r in returns) / (n - 1))
    if sd == 0.0:
        return 0.0
    return mean / sd * math.sqrt(periods_per_year)


def summarize(trades: list[Trade], returns: list[float], cost_per_side: float = 0.0) -> dict[str, float | int]:
    curve = equity_curve(returns)
    wins = sum(1 for t in trades if net_move(t, cost_per_side) > 0)
    return {
        "trades": len(trades),
        "hit_rate": wins / len(trades) if trades else 0.0,
        "cumulative_return": curve[-1] / curve[0] - 1.0,
        "sharpe": sharpe(returns),
        "max_drawdown": max_drawdown(curve),
        "trades_per_period": len(trades) / len(returns) if returns else 0.0,
    }
