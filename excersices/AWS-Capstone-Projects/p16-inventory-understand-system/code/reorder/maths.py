"""Reorder maths: reorder point, safety stock and economic order quantity (EOQ).

Rounding rule for every unit quantity: round UP to the next whole unit (ROUND_CEILING).
Rounding down can leave the shelf empty before the next delivery. See docs/adr/ADR-001.

Use Decimal, never float: Decimal(0.1) is not 0.1. Floats are refused with an error value.
Bad input returns Result(error=...) instead of raising, so an agent or a CSV row with a typo gets a value it can report.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_CEILING, Decimal
from typing import Any


@dataclass(frozen=True)
class Result:
    value: Decimal | Decision | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def _to_decimal(name: str, raw: Any) -> Decimal | str:
    if isinstance(raw, (bool, float)):
        return f"{name} must be a Decimal or int, not {type(raw).__name__}"
    try:
        return Decimal(raw)
    except (ArithmeticError, TypeError, ValueError):
        return f"{name} must be a number, got {raw!r}"


def _prepare(
    values: dict[str, Any], positive: frozenset[str] = frozenset()
) -> tuple[dict[str, Decimal], str | None]:
    """Convert every input to Decimal. Reject NaN, negatives, and zero where the name is in `positive`."""
    prepared: dict[str, Decimal] = {}
    for name, raw in values.items():
        number = _to_decimal(name, raw)
        if isinstance(number, str):
            return {}, number
        if not number.is_finite():
            return {}, f"{name} must be a finite number"
        if number < 0:
            return {}, f"{name} must be zero or more, got {number}"
        if name in positive and number == 0:
            return {}, f"{name} must be above zero"
        prepared[name] = number
    return prepared, None


def _round_up(value: Decimal) -> Decimal:
    return value.to_integral_value(rounding=ROUND_CEILING)


def reorder_point(avg_daily_demand: Any, lead_time_days: Any, safety_stock: Any) -> Result:
    """Reorder point (ROP): the stock level that triggers a new order.

    Formula:  ROP = d x L + SS, then round up to a whole unit.
      d  = average units sold per day
      L  = supplier lead time in days
      SS = safety stock (see safety_stock)

    Worked example (every number shown):
      d = 12 units/day, L = 5 days, SS = 20 units
      d x L = 12 x 5 = 60
      ROP   = 60 + 20 = 80
      ceil(80) = 80, so value = 80

    Zero demand: d = 0 and SS = 0 give ROP = 0. Nothing sells, so nothing triggers an order.
    """
    values, error = _prepare(
        {"avg_daily_demand": avg_daily_demand, "lead_time_days": lead_time_days, "safety_stock": safety_stock}
    )
    if error:
        return Result(error=error)
    rop = values["avg_daily_demand"] * values["lead_time_days"] + values["safety_stock"]
    return Result(value=_round_up(rop))


def safety_stock(z: Any, sigma_daily: Any, lead_time_days: Any) -> Result:
    """Safety stock (SS): a buffer for demand variation during the lead time.

    Formula:  SS = z x sigma_d x sqrt(L), then round up.
      z       = service factor. 1.65 is about a 95% cycle service level (1.645 is the more exact value)
      sigma_d = standard deviation of daily demand, in units per day
      L       = lead time in days

    Worked example (every number shown):
      z = 1.65, sigma_d = 4 units/day, L = 9 days
      sqrt(L) = sqrt(9) = 3
      z x sigma_d = 1.65 x 4 = 6.6
      SS = 6.6 x 3 = 19.8
      ceil(19.8) = 20, so value = 20

    Zero variation: sigma_d = 0 gives SS = 0.
    """
    values, error = _prepare({"z": z, "sigma_daily": sigma_daily, "lead_time_days": lead_time_days})
    if error:
        return Result(error=error)
    ss = values["z"] * values["sigma_daily"] * values["lead_time_days"].sqrt()
    return Result(value=_round_up(ss))


def economic_order_quantity(annual_demand: Any, order_cost: Any, holding_cost_per_unit_year: Any) -> Result:
    """Economic order quantity (EOQ): the order size that balances ordering cost against holding cost.

    Formula:  EOQ = sqrt(2 x D x S / H), then round up.
      D = annual demand, in units per year
      S = fixed cost per order, in money
      H = holding cost per unit per year, in money

    Worked example (every number shown):
      D = 1200 units/year, S = 50 per order, H = 6 per unit per year
      2 x D x S = 2 x 1200 x 50 = 120000
      divided by H: 120000 / 6 = 20000
      sqrt(20000) = 141.4213... (about 141.42)
      ceil(141.42...) = 142, so value = 142

    Zero demand: D = 0 gives EOQ = 0. S and H must be above zero, because H is a divisor
    and a free order is not a real cost.
    """
    values, error = _prepare(
        {
            "annual_demand": annual_demand,
            "order_cost": order_cost,
            "holding_cost_per_unit_year": holding_cost_per_unit_year,
        },
        positive=frozenset({"order_cost", "holding_cost_per_unit_year"}),
    )
    if error:
        return Result(error=error)
    eoq_squared = 2 * values["annual_demand"] * values["order_cost"] / values["holding_cost_per_unit_year"]
    return Result(value=_round_up(eoq_squared.sqrt()))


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
