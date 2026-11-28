# ADR-002: Draft-only reorder, no write tools for the agent

**Status:** accepted for this project. **Date:** 26 Nov 2026. **Amended:** 27 Nov 2026 (four tools, chat log write, and the `POST /inventory` product upsert).

## Context

The course's inventory tool class exposes `check_stock` and `update_stock`. An agent that can write stock lets the model choose the SKU, the quantity and the moment of the write. Text inside a product name or a user message can steer those choices. A wrong write also changes numbers the team trusts.

## Decision

The agent has four tools: `check_stock` (read), `low_stock_items` (read), `calculate_reorder` (pure maths on numbers the user gives, no database) and `draft_reorder`. `draft_reorder` returns a dict with `status: "draft_not_sent"` and writes nothing. There is no `update_stock` and no order table. The API has two writes: the chat log row (`chat_log`), and `POST /inventory`, which upserts one product's reference data (name, supplier, price, demand, lead time, cushion). Neither touches `stock_movements`, and the request body has no stock field. The database role enforces it: `inventory_app` has no write to `stock_movements` (`scripts/least_privilege.sql`).

## Alternatives

| Option | Why not (for now) |
|---|---|
| Keep `update_stock` and trust the prompt | The prompt is not a security boundary |
| Keep `update_stock` behind a `confirm=true` argument | The model sets that argument itself, so it is no check |
| Add approval with LangGraph `interrupt()`, Trip Buddy style | Correct direction, but it adds a write path. Planned as an extra phase, after the eval exists |

## Consequences

- Stock changes come from outside this app: receipts that a person or a system of record enters, and the seed script for demo data.
- The agent cannot correct a wrong number. The team fixes it at the source.
- The eval has a "zero writes" target (DESIGN section 10), and it is structural: no tool can write.
- Before any write tool is added, the approval flow must bind to a payload hash, as Trip Buddy's bookings do.
