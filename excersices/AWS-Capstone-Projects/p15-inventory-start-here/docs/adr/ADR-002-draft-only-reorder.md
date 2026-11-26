# ADR-002: Draft-only reorder, no write tools for the agent

**Status:** accepted for this project. **Date:** 26 Nov 2026.

## Context

The course's inventory tool class exposes `check_stock` and `update_stock`. An agent that can write stock lets the model choose the SKU, the quantity and the moment of the write. Text inside a product name or a user message can steer those choices. A wrong write also changes numbers the team trusts.

## Decision

The agent has three tools: `check_stock` (read), `low_stock_items` (read) and `draft_reorder`. `draft_reorder` returns a dict with `status: "draft_not_sent"` and writes nothing. There is no `update_stock` and no order table.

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
