# ADR-006: Reorder maths computed in Python from demand, lead time and safety stock; no stored reorder point

**Status:** accepted for this project. **Date:** 27 Nov 2026.

## Context

The site's app answers "Should I reorder SKU002?" with the course's formula: reorder point = daily demand x lead time + safety stock, then the quantity and the days left. An earlier draft of this project stored `reorder_point` and `order_quantity` as columns, which cannot follow a change in demand. A stored quantity also hides the formula from the learner.

## Decision

Store the three inputs in `products`: `avg_daily_demand` (Numeric 10,2), `lead_time_days` and `safety_stock`. Compute the rest in `code/app/agent/reorder.py`, with `Decimal` for demand and days and `int` for units. Order quantities round up (`ROUND_CEILING`) to whole units. Days to reorder round half to even to one place, so the site's 1.25 days shows as "about 1.2".

The same function serves three callers: `check_stock`, `draft_reorder` and the `calculate_reorder` tool (numbers with no SKU).

## Alternatives

| Option | Why not |
|---|---|
| Store `reorder_point` (the first draft) | Stale as soon as demand changes. Two sources of truth |
| Ask the model to do the arithmetic | Money and cost maths are code (AGENTS.md). The model can get the sum wrong |
| A forecast model | Real replenishment needs forecasting, seasonality and order minimums. The site says so, and it is out of scope here |

## Consequences

- Every number in a reply comes from one function, so the live eval can check it against SQL.
- Changing the formula means changing one module and its tests (`tests/test_reorder.py`).
- The rounding rules are a choice. Quantities round up because a part short of the reorder point is worse than one extra unit. Days use half to even, to match the site's worked example.
- Units are whole in the draft. The `estimated_total` is `Decimal` quantized to cents with `ROUND_HALF_UP`, in `draft_reorder` (`code/app/agent/tools.py`).
