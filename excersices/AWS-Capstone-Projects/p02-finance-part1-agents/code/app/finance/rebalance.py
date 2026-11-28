"""Rebalancing rules as Decimal checks (Lab 2B). Weights are percentages by sector and must total 100.

The model proposes trades in text. Code checks the rules before and after, so a trade that breaks a rule
is reported, never silently accepted.
"""

from dataclasses import dataclass
from decimal import Decimal

DEFENSIVE_SECTORS = frozenset({"Healthcare", "Utilities"})


@dataclass(frozen=True)
class RebalanceRules:
    max_sector_pct: Decimal = Decimal("35")  # no sector above 35 percent
    min_defensive_pct: Decimal = Decimal("30")  # Healthcare plus Utilities at least 30 percent


def rule_violations(weights: dict[str, Decimal], rules: RebalanceRules) -> list[str]:
    """Return one message per broken rule. An empty list means the portfolio passes."""
    problems: list[str] = []
    total = sum(weights.values(), Decimal("0"))
    if total != Decimal("100"):
        problems.append(f"weights add up to {total}, not 100")
    for sector, pct in weights.items():
        if pct > rules.max_sector_pct:
            problems.append(f"{sector} is {pct} percent, above the {rules.max_sector_pct} percent cap")
    defensive = sum((weights.get(s, Decimal("0")) for s in DEFENSIVE_SECTORS), Decimal("0"))
    if defensive < rules.min_defensive_pct:
        problems.append(f"Healthcare plus Utilities is {defensive} percent, below the {rules.min_defensive_pct} floor")
    return problems


def apply_trades(weights: dict[str, Decimal], trades: dict[str, Decimal]) -> dict[str, Decimal]:
    """Apply percentage-point changes. Trades must net to zero and no sector may go below zero."""
    if sum(trades.values(), Decimal("0")) != Decimal("0"):
        raise ValueError("trades must net to zero: money sold equals money bought")
    result = dict(weights)
    for sector, change in trades.items():
        new_pct = result.get(sector, Decimal("0")) + change
        if new_pct < 0:
            raise ValueError(f"cannot sell more {sector} than is held")
        result[sector] = new_pct
    return result
