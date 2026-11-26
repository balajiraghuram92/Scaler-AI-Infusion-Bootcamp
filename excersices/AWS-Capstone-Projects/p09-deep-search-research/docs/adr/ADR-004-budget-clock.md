# ADR-004: Budget in plain Python, checked between steps, with an injected clock

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** A run must stop on search count, page count and wall-clock time. The stop must be visible in the memo. The model must not set its own limits. Tests must reach the deadline without sleeping.
- **Options:**
  - (a) State the limits in the prompt.
  - (b) A plain-Python `Budget` enforced by code, with time from an injected clock.
  - (c) Kill a thread or process when the timer fires.
- **Decision:** (b).
  - **Search cap:** the planner's list is cut to `min(max_searches, max_pages)`. The memo states how many were dropped.
  - **Page cap:** each worker gets a quota of `max_pages // n` and trims its results to it. The total cannot exceed `max_pages`.
  - **Wall clock:** `expired(started_at, clock(), timeout_s)` is checked before planning, before each search, and before writing. The clock is `time.monotonic` in production and a fake in tests.
- **Consequences:**
  - A search already in flight can overrun the limit by one provider call. Python cannot safely kill a blocking call, so this is accepted in v1. The fix is an HTTP timeout on the search client (DESIGN section 12, item 4).
  - Every stop writes a `budget_notes` entry, and `finalize` turns it into a `Stopped:` line. The model never writes the budget text.
  - A run that stops early returns partial findings. The memo status says so.
- **Tests:** `tests/test_budget.py` (search cap, wall-clock stop, quota trim, zero limits rejected).
- **Revisit when:** live runs overrun the limit by more than 10%, or runs get longer than a request timeout. At that point, move the run to a background job with a checkpointer.
