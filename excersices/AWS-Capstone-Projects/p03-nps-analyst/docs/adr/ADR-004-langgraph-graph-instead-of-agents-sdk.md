# ADR-004: A fixed-edge LangGraph graph instead of the OpenAI Agents SDK orchestrator

- **Status:** accepted (swap from the course page; fix pass 27 Nov 2026)
- **Date:** 27 Nov 2026

## Context
The site builds the team with the OpenAI Agents SDK: each specialist is `Agent(name, instructions, tools, model)`, and a director agent calls them with `.as_tool()`. The repo rule (AGENTS.md) says LLM calls go through LangChain or LangGraph integrations, and the learner's platform is Azure AI Foundry. So the SDK cannot be used as the site describes.

The site's requirement behind the swap is three phases: parallel analysis, then dependent planning, then synthesis, with a fact check after the writer.

## Decision
- Orchestration: a `StateGraph` with fixed edges (DESIGN D1). `add_edge(ANALYSTS, "action_planner")` is the fan-in; the three analysts fan out from `route_after_settings`.
- Agents: plain nodes (`AnalystNodes`, `TeamNodes`) that each call one prompt through `enquire_llm` or `enquire_text`. The node is the agent; the prompt holds its instructions (`app/prompts.py`), and its tools are plain Python functions (`app/tools/`) that the node calls before the model step.
- Hand-offs: Pydantic models (`app/schemas.py`) parsed from JSON text (ADR-002).
- The director is the graph wiring, not an LLM. It cannot decide to skip an analyst.

## Alternatives
1. **OpenAI Agents SDK with `.as_tool()` (the site).** The director is an LLM that chooses the order. The SDK is a vendor dependency outside the repo rule, and the calls cannot be tested offline without a provider path.
2. **LangChain agents with `bind_tools` (learner N3).** The model picks its own tool calls. Numbers are then copied by the model (ADR-001).
3. **Fixed-edge LangGraph graph (chosen).** Order and parallelism are testable; the model only writes words.

## Consequences
- Good: the parallel phase is visible in the trace (`app/trace.py`, `app/cli.py --trace`), and the planner waits for all three analysts by construction.
- Good: every test runs offline with `RoutedFakeChat`.
- Cost: the director does not reason about which specialist to call. The site's "agent decides" is replaced by "the graph decides". This is the trade-off the rubric's "Agent design" item must name.
- Cost: no `.as_tool()` nesting. A future sub-agent would be a subgraph.

## Verify
- `tests/test_cli.py::test_trace_shows_the_three_analysts_before_the_planner` checks the fan-in order in the trace (offline).
- `tests/test_graph_flow.py::test_three_analysts_run_by_role_and_the_planner_waits_for_all_three` checks the same in the graph.
