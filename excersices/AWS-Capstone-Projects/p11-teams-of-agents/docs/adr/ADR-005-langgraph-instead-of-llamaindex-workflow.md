# ADR-005: LangGraph with fixed edges instead of LlamaIndex AgentWorkflow handoffs

- **Status:** Accepted for the code as written. Not yet run.
- **Date:** 27 Nov 2026
- **Code:** `app/health/graph.py`, `app/claims/fraud_debate.py`, `app/claims/graph.py`

## Context

The site's Section 7 to 9 labs use LlamaIndex `AgentWorkflow` with `FunctionAgent` and `can_handoff_to`. An LLM chooses the next agent from a list. AGENTS.md requires LangChain or LangGraph for every LLM call.

## Decision

1. Every lab runs on LangGraph `StateGraph`. Edges are fixed in code (`add_edge`, `add_conditional_edges`). No LLM chooses the next node.
2. Each transition writes an audit event (`node_done`, `escalated`) instead of an LLM handoff reason. The reason is the code path, and it is logged.
3. The LLM only produces labels or numbers inside one node. Routing reads those labels with a dictionary (`ROUTING` in `fraud_debate.py`).

## Alternatives considered

- **LlamaIndex `AgentWorkflow`.** Matches the site's code, but it breaks AGENTS.md, and the site's own privacy trap (the initial state is pasted into the first prompt) shows the cost of a framework that moves state for you.
- **LLM handoffs with a reason argument.** The site uses them for a teaching point. Our claims and committee orders are always the same, so an LLM choice adds a call and a failure path with no benefit.

## Consequences

- We do not reproduce the site's "handoff or agent-as-tool" choice. Section 0 of DESIGN.md says so.
- Dynamic control (an LLM choosing the next specialist) is not built. It is a learner decision if a case needs it.
- Callbacks for tracing use LangChain's `BaseCallbackHandler` (`app/core/trace.py`). Verify on first run that nested calls inside nodes inherit the callbacks.
