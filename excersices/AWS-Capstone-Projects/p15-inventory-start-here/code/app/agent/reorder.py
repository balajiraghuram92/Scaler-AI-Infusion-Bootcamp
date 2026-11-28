"""Reorder maths in plain Python. The model never does this arithmetic (AGENTS.md: cost maths is code).

The course's teaching formula, with the course's numbers:
  reorder point   = avg_daily_demand x lead_time_days + safety_stock
  reorder now     = on_hand <= reorder point
  order quantity  = reorder point + avg_daily_demand x lead_time_days - on_hand, rounded up to whole units
  days to reorder = (on_hand - reorder point) / avg_daily_demand, only when no reorder is due
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_HALF_EVEN, Decimal

DAYS_PLACES = Decimal("0.1")


@dataclass(frozen=True)
class ReorderResult:
    reorder_point: Decimal
    reorder_now: bool
    order_quantity: int  # 0 when no reorder is due
    days_to_reorder: Decimal | None  # None when a reorder is due now


def calculate(on_hand: int, avg_daily_demand: Decimal, lead_time_days: int, safety_stock: int) -> ReorderResult:
    if on_hand < 0 or lead_time_days < 0 or safety_stock < 0:
        raise ValueError("on hand stock, lead time and safety stock must not be negative")
    if avg_daily_demand <= 0:
        raise ValueError("average daily demand must be greater than zero")

    point = avg_daily_demand * lead_time_days + safety_stock
    if on_hand <= point:
        needed = point + avg_daily_demand * lead_time_days - on_hand
        quantity = int(needed.to_integral_value(rounding=ROUND_CEILING))
        return ReorderResult(point, True, quantity, None)

    days = (Decimal(on_hand) - point) / avg_daily_demand
    return ReorderResult(point, False, 0, days.quantize(DAYS_PLACES, rounding=ROUND_HALF_EVEN))
