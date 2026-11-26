# ADR-001: One search and fetch worker per check, through LangGraph `Send`

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** The planner decides up to five checks at run time. Each check needs a web search and then several page fetches, all of which wait on the network. The work must run in parallel, and each check should appear as its own step in a trace.
- **Options:**
  - (a) One node that runs `asyncio.gather` over all checks.
  - (b) A fixed set of worker nodes, one for each possible check.
  - (c) LangGraph `Send` with one payload per check, and `operator.add` reducers on the result keys.
- **Decision:** (c). This is the same pattern as p09 ADR-001.
- **Why:** The check count is known only after planning, so (b) needs a guess about the maximum. With (c), each check is a graph step with its own input, so it shows in traces. The reducers make the fan-in explicit: no worker writes a shared dictionary. Option (a) hides every search inside one node.
- **Consequences:**
  - Workers are `async` functions. Search and fetch run through `ToolGate`, so a refused name is recorded.
  - The page quota is fixed per worker (`max_pages // checks`), so the total cannot exceed `max_pages` no matter how the workers interleave.
  - Results arrive in completion order. `merge` assigns source ids by sorted URL, so the report is the same on every run.
  - No per-branch retry in v1. A failed search is recorded and the run continues.
- **Tests:** `tests/test_fanout.py` (one `Send` per check; quota split; one search per check; a failed search does not fail the run).
- **Revisit when:** a check needs retries with backoff, or a branch has to wait for a person to answer.
