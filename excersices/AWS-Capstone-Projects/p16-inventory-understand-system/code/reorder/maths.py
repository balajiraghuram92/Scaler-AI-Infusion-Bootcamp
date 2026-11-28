"""Reorder maths: reorder point, safety stock and economic order quantity (EOQ).

Rounding rule for every unit quantity: round UP to the next whole unit (see common.py, ADR-001).
The input rules and the Result type live in common.py. The site's decision (reorder now, quantity,
days left) lives in decision.py. Use Decimal, never float: floats come back as Result errors.
"""

from __future__ import annotations

from typing import Any

from reorder.common import Result, _prepare, _round_up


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

    Zero demand is refused (decided 28 Nov 2026, DESIGN section 12 item 4): the rule is p15's, in
    p15's app/agent/reorder.py, where a demand of zero raises an error. An error value here, not ROP = 0.
    """
    values, error = _prepare(
        {"avg_daily_demand": avg_daily_demand, "lead_time_days": lead_time_days, "safety_stock": safety_stock},
        positive=frozenset({"avg_daily_demand"}),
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
