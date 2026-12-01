# ADR-004: Deterministic Python Cost Maths (`trip_cost`) Outside the LLM

**Status:** Accepted

## Context
LLMs miscalculate ceiling room counts (`ceil(people / 2)`), integer splits, and multi-night totals, and duplicated cost formulas across `store.py`, `tools.py`, and `booking_agent/main.py` risk `409 Price mismatch` failures if they drift.

## Decision
Centralize all pricing math in a single pure-Python function `trip_cost(...)` inside `api/bots/trip_buddy/store.py`, called directly by the `compute_trip_cost` tool (`api/bots/trip_buddy/tools.py`), `build_plan_from_db` (`store.py`), and `booking_agent/main.py`. The LLM recommends a `stay_name`, `_pick_recommended_stay` resolves it deterministically from `ToolMessage` rows, and `build_plan_from_db` re-validates the stay and price cap from Postgres.

## Consequences
- Zero hallucinated totals; if the user rejects, `build_plan_from_db` enforces `max_room_price = prev_price - 1` deterministically.
- If the LLM recommends a stay outside the place or above cap, code safely falls back to the cheapest valid stay.

## Alternatives Considered
- **Asking the LLM to output JSON with `stay_id` and `total_per_person`:** Rejected because an LLM-supplied ID or total bypasses DB constraints and increases prompt-injection risk.
