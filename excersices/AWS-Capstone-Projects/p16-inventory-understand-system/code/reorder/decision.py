"""The site's reorder decision for one SKU: reorder now or not, the reorder point, the quantity and the days left.

Split out of maths.py on 27 Nov 2026 (DESIGN D8). The formulas are the same as maths.py. No I/O.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from reorder.common import Result, _prepare, _round_up
from reorder.maths import reorder_point


@dataclass(frozen=True)
class Decision:
    """The site's reorder decision for one SKU."""

    reorder_now: bool
    reorder_point: Decimal
    quantity: Decimal  # units to order; 0 when no order is needed yet
    days_left: Decimal  # days until the reorder point; 0 when reorder_now is True


def reorder_decision(current_stock: Any, avg_daily_demand: Any, lead_time_days: Any, safety_stock: Any) -> Result:
    """Reorder decision, quantity and days left, using the site's formulas.

    Formulas:
      ROP      = d x L + SS, rounded up (see reorder_point)
      reorder  = current stock <= ROP
      quantity = ROP + d x L - current stock, rounded up (only when reordering)
      days left = (current stock - ROP) / d (only when not reordering)

    Worked examples (the site's table, every number shown):
      SKU001: d = 10, L = 7, SS = 20, stock = 100
        ROP = 10 x 7 + 20 = 90, 100 > 90, days left = (100 - 90) / 10 = 1.0
      SKU002: d = 8, L = 5, SS = 15, stock = 40
        ROP = 8 x 5 + 15 = 55, 40 <= 55, quantity = 55 + 40 - 40 = 55
      SKU003: d = 5, L = 10, SS = 10, stock = 200
        ROP = 5 x 10 + 10 = 60, 200 > 60, days left = (200 - 60) / 5 = 28.0

    Zero demand with stock above the ROP has no days left, so it returns an error value.
    This is a stated choice (DESIGN section 12, item 4): the site is silent on this case.
    """
    values, error = _prepare(
        {
            "current_stock": current_stock,
            "avg_daily_demand": avg_daily_demand,
            "lead_time_days": lead_time_days,
            "safety_stock": safety_stock,
        }
    )
    if error:
        return Result(error=error)
    rop_result = reorder_point(values["avg_daily_demand"], values["lead_time_days"], values["safety_stock"])
    if not rop_result.ok:
        return rop_result
    stock, demand, rop = values["current_stock"], values["avg_daily_demand"], rop_result.value
    if stock <= rop:
        quantity = _round_up(rop + demand * values["lead_time_days"] - stock)
        return Result(value=Decision(True, rop, quantity, Decimal(0)))
    if demand == 0:
        return Result(error="avg_daily_demand must be above zero to count days left")
    return Result(value=Decision(False, rop, Decimal(0), (stock - rop) / demand))
