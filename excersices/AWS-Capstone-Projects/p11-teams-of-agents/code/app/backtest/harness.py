"""Walk-forward harness: each period, decide with data up to that date only, hold one period, record the result.

`decide(ticker, as_of)` is the only place a decision comes from. In the live run it wraps the committee, and the
committee must use point-in-time data (see code/README.md). `random_decide` is the free dry run.
"""

import random
from collections.abc import Callable
from typing import Any

from app.backtest.metrics import Trade, summarize, weekly_returns

Decide = Callable[[str, str], dict[str, Any]]  # returns {"action": "BUY"|"HOLD"|"SELL", "size_pct": float, "vetoed": bool}


def price_on_or_before(series: list[tuple[str, float]], when: str) -> float | None:
    """Last close on or before `when` (a holiday Friday uses Thursday). `series` is sorted by date."""
    last = None
    for day, close in series:
        if day > when:
            break
        last = close
    return last


def walk_forward(decide: Decide, prices: dict[str, list[tuple[str, float]]], periods: list[str]) -> list[Trade]:
    """`periods` are the decision dates in order; each decision is closed on the next date."""
    trades: list[Trade] = []
    for start, end in zip(periods, periods[1:]):
        for ticker, series in prices.items():
            decision = decide(ticker, start)
            if decision["action"] == "HOLD" or decision["vetoed"] or decision["size_pct"] <= 0:
                continue  # the risk gate always wins: a vetoed decision opens nothing
            entry = price_on_or_before(series, start)
            exit_price = price_on_or_before(series, end)
            if entry is None or exit_price is None:
                continue
            trades.append(Trade(start, end, ticker, decision["action"], float(decision["size_pct"]), entry, exit_price))
    return trades


def run_backtest(decide: Decide, prices: dict[str, list[tuple[str, float]]], periods: list[str],
                 cost_per_side: float = 0.0) -> dict[str, Any]:
    trades = walk_forward(decide, prices, periods)
    returns = weekly_returns(trades, periods[1:], cost_per_side)
    return {"summary": summarize(trades, returns, cost_per_side), "trades": trades, "returns": returns}


def random_decide(ticker: str, as_of: str) -> dict[str, Any]:
    """Free stand-in with the committee's output shape. Seeded per ticker and date, so reruns match."""
    rnd = random.Random(f"{ticker}{as_of}")
    action = rnd.choice(["BUY", "BUY", "HOLD"])
    size = rnd.choice([1.0, 1.5, 2.0]) if action == "BUY" else 0.0
    return {"action": action, "size_pct": size, "vetoed": rnd.random() < 0.1}


def from_committee_result(result: dict[str, Any], position_pct: float) -> dict[str, Any]:
    """Map a committee run to the harness shape. An escalated run is a HOLD, never a guessed BUY."""
    if result.get("status") == "escalated":
        return {"action": "HOLD", "size_pct": 0.0, "vetoed": True}
    verdict = result.get("verdict") or {}
    buy = verdict.get("final_decision") == "BUY"
    return {"action": "BUY" if buy else "HOLD", "size_pct": position_pct if buy else 0.0,
            "vetoed": bool(verdict.get("overridden_by_risk"))}
