# ADR-001: LangGraph instead of CrewAI for the agent team

Status: accepted (26 Nov 2026). Course step replaced (CrewAI).

## Context

The course builds the agent team with CrewAI: a router, a retriever and two graders, each a crew agent with a role, a goal and a task. CrewAI decides the order of work and how many times a task repeats. The repo rules say every LLM call goes through LangChain or LangGraph classes. Trip Buddy already uses a LangGraph `StateGraph` with conditional edges, so the learner has one framework to read and one loop to reason about.

This project needs three things that are hard to test if the framework owns the loop: an exact round cap, a trace of which node ran, and offline runs with scripted replies.

## Decision

Use a LangGraph `StateGraph` with plain node functions and conditional edges (`app/graph/build.py`). Each course "agent" becomes a node with one prompt contract (`app/graph/prompts.py`). Each course "task" becomes a state field. Each course "process" becomes an edge.

| CrewAI concept | Here |
|---|---|
| Crew | `build_agent_graph(deps)` |
| Agent (role, goal) | one node function plus its prompt |
| Task | a state transition and its output field |
| Process (sequential or hierarchical) | the edges in `build.py` |
| Delegation and tools | the graph calls tools; the model never does |

## Alternatives

| Option | Why not |
|---|---|
| CrewAI (course) | Role objects and task objects hide the control flow. The round cap and the trace are harder to assert offline. Not the repo's framework. |
| Microsoft Agent Framework or Foundry Agent Service | Managed hosting that is useful later (AZURE_REPLACEMENTS: very high priority). Overkill for a graph with four decisions, and harder to test offline. Keep as a later comparison. |
| A hand-written `while` loop | Works, but loses the graph picture, the per-node trace and the checkpoint option that LangGraph gives for free. |

## Consequences

- Good: every path is in one file (`build.py`), and the tests assert exact node traces.
- Good: the round cap is one function (`retry_or_refuse`), easy to test at 1, 2 and 3.
- Good: the learner keeps one framework across Trip Buddy and this project.
- Cost: no role-play prompts or built-in agent memory, so the prompts and the state carry all of it.
- Cost: more code than the course's CrewAI version. That is the point of the exercise.

## When to revisit

- A team of agents needs its own tools, its own memory and its own hosting. Then compare with the Foundry Agent Service (phase 9 or a later project).
- LangGraph's API changes in a way that breaks the conditional edges.
