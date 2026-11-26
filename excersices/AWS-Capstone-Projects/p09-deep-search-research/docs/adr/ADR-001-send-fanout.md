# ADR-001: Parallel search with LangGraph `Send`

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** The planner decides 1 to 5 sub-questions at run time. Each needs a web search that waits on the network. The searches must run in parallel, and each one should show as its own step in traces.
- **Options:**
  - (a) One node that calls `asyncio.gather` over the sub-questions.
  - (b) A fixed set of search nodes, one per possible sub-question.
  - (c) LangGraph `Send` with one payload per sub-question, and `operator.add` reducers on the result keys.
- **Decision:** (c).
- **Why:** The count is only known after planning, so (b) needs a guess about the maximum. With (c), each branch is a graph step with its own input, so it shows in traces. The reducers make the fan-in explicit: no worker writes to a shared dict. (a) hides every search inside one node.
- **Consequences:**
  - Workers are plain functions, run by LangGraph's executor.
  - The wall-clock check happens between steps, so a search already in flight can overrun the limit (ADR-004).
  - No per-branch retry in v1.
  - Every worker's result goes through the reducer, so the order of results depends on timing. `collect` sorts the hits before it assigns ids, so the memo stays deterministic.
- **Tests:** `tests/test_fanout.py` (one call per sub-question; one failed search does not fail the run).
- **Revisit when:** we need per-branch retries with backoff, or a branch has to wait for a human.
