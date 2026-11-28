# ADR-001: LangGraph router with graders, not CrewAI

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** The review has a fixed set of steps and two places where a decision depends on the path taken: whether open-web research runs, and whether an LLM answer is trusted. The learner's stack is LangGraph (Trip Buddy, p06, p13). The repo's coding rules require LangChain or LangGraph classes for every LLM call, and a pause for a human that can be resumed.
- **Options:**
  - (a) CrewAI: role-based agents that talk to each other.
  - (b) LangGraph `StateGraph` with conditional edges. The router is a function of state. Graders are nodes or helper calls that return a verdict.
  - (c) One long function with `if` statements and no graph.
- **Decision:** (b). The router (`app/graph/router.py`) is plain Python: it reads the vendor domain and the requirement categories and returns `run` or `skip`. The conditional edge after `rule_match` reads that flag. The policy answer and the two graders are the only model calls. The router makes none, and each grader can only downgrade a verdict to `unknown`.
- **Why:**
  - LangGraph gives typed state, conditional edges, `interrupt()` and a checkpointer in one place. The approval gate needs all three. CrewAI would have to add them around its agents.
  - CrewAI agents decide by conversation. The reviewer could not point at the step that produced a verdict. A graph shows the path in the trace.
  - The router is code, not a model. The same vendor and requirement list always give the same path, so the test can check it.
- **Consequences:**
  - The graph is wired by hand in `orchestrate.py`. Adding a step means editing the wiring and the tests together.
  - The router is not "agentic" in the sense of an LLM choosing tools. That is a deliberate choice: a model choosing whether to skip research would make the decision hard to test and hard to explain.
- **Tests:** `tests/test_graph_flow.py::test_nodes_run_in_contract_order` (the path with and without research); `test_low_risk_review_runs_in_order_and_finishes` (research skipped).
- **Revisit when:** a step needs a model to choose among tools at run time, or the number of branches makes the wiring hard to read.
