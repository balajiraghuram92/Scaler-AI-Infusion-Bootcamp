# issue-intel tracker

Status: `☐` not started · `◐` in progress · `☑` verified (tests run, learner reviewed)

| Chunk | Item | Status | Evidence |
|---|---|---|---|
| II1 | Non-AI foundation: synthetic repo, git/pytest wrappers, AST counterpart, branch rule, orchestrator, graph, MCP fixtures | ◐ | 32 offline tests pass (`tests/issue_intel`) |
| II1 | Regression gate: ported ACME-123 test must fail before and pass after; `bug_reproduced` / `regression_passes` on each branch | ◐ | Covered by `test_backport_and_graph.py` |
| II1 | AI chunk: LLM hunk adapter behind `PATCH-POINT II1-c` | ☐ | Test double only |
| II1 | Learner review of PATCH-POINTs II1-a (selection), II1-b (threshold), II1-c (adapter) | ☐ | — |
| II2 | Multi-agent fix flow (triage via MCP, fix agent, backport as subgraph, review) | ☐ | — |
| II3 | Issue intelligence RAG (hybrid search, rerank, cited synthesis, approval token) | ☐ | — |
| II4 | Eval: 8 seeded bugs, 10-question retrieval set | ☐ | — |

Open items: the adapter is not an LLM yet; only the first changed function is backported; the regression port is a regex rename (see README "Known gaps").
