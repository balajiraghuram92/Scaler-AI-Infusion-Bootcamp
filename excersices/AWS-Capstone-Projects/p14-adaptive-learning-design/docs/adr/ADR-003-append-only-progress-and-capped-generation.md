# ADR-003: Append-only progress events and reserve-then-settle cost cap

**Status:** accepted (design). Code in `code/app/progress.py`, `code/app/cost_cap.py`.

## Context

Progress is written about 347 times a second on average (1,042 at peak). A mutable "completed" flag per learner and lesson would need row locks on every write and would lose history. The LLM cap must stay correct when calls time out after the provider has billed.

## Options for progress

1. **Mutable status row** per learner and lesson: simple reads, but lost history and write contention.
2. **Append-only event log (chosen):** "completed" is derived by a query on `(learner_id, event_type)`.
3. **Materialised view or counter table:** fast reads, but another consistency path to test. Consider it when the NOT IN query is measured as slow.

## Options for the cost cap

1. **Sum after the call:** a burst of concurrent calls all pass the check and overshoot.
2. **Check then call then add:** the same race as option 1, with a window for the call itself.
3. **Reserve worst case, call, settle to actual (chosen):** `reserve` adds the estimate to `reserved_paise` under a row lock. `settle` removes the reservation and adds the actual cost. If the call raises, settle charges the worst case.

## Decision

- Progress: an append-only table. The code has only `record_progress` (insert). There is no update or delete function.
- Cost cap: `DailyCostCap.reserve` and `settle` on `llm_spend_daily`, one row per UTC day. `Decimal` maths rounded up to whole paise.

## Consequences

- A learner's history is never overwritten. Replay and audit are possible.
- Derived "completed" needs an index on `(learner_id, event_type)`. The next-lesson query uses a NOT IN subquery; measure it in phase 7.
- Reservations leaked by a crash count against the day's cap until it rolls over. This fails closed, which is the safe direction.
- The threading lock covers one process. On PostgreSQL, `SELECT ... FOR UPDATE` covers several processes. SQLite (tests) is single-process only.
- Partition `progress_events` by month before the table reaches its 2-year size (about 2.6 TB raw).
