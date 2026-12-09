# issue-intel: backporting automation (interview sprint II1)

Synthetic-only prototype. Company "Acme Engine", ticket `ACME-123`, versions `2021.3` / `2022.3`. Nothing here is real company code or data.

## What it is

A bug fix merged to trunk (`main`) is backported to the release branches it affects.

1. **Select targets:** `release/<v>` branches that exist, are affected by the ticket, and are not EOL, newest first.
2. **Find the counterpart** of the fixed trunk function on the target branch (exact name first, then AST shape).
3. **Port the regression test:** the test functions the fix adds are rewritten for the counterpart's import path and name (`port_regression_test`).
4. **Reproduce:** run the ported test alone on the pre-fix branch. It must FAIL (`bug_reproduced`). If it passes, the bug is not there: `needs_human` ("fix did not reproduce on branch").
5. **Apply the fix:** cherry-pick (`-x`) onto `backport/ACME-123-<v>`. On conflict, abort and ask the injected adapter for the adapted counterpart file.
6. **Verify:** commit the ported test, run it alone (it must PASS, `regression_passes`) and run the full suite (60 s timeout). A failing regression is `needs_human` ("regression still failing").
7. **Classify:** `clean` (cherry-pick, reproduced, regression passes, suite green), `adapted` (same, via the adapter), or `needs_human`.
8. **Approval:** one PR-style record per branch. A LangGraph `interrupt()` waits for code-owner approval. No side effects happen above the interrupt.

## Labels

- [REAL] The origin: a support org migrated trackers, VCS and chat, and the backport work started there. The interview story is built on this.
- [DESIGN] The backport flow, branch selection rule, AST counterpart mapping, outcome classes, and the approval interrupt.
- [PROTOTYPE ADD] Synthetic repo fixture, JSON fixtures, read-only MCP servers, in-memory state. The LLM adapter is only a fake in tests.

## Files

| File | Role |
|---|---|
| `repo_fixture.py` | Builds the synthetic `acme-engine` git repo (main, release/2022.3, release/2021.3, fix commit) |
| `gitops.py` | `git` and `pytest` subprocess wrappers: cherry-pick, abort, commit, diff, test run |
| `ast_map.py` | Function lists with shape hashes, and counterpart matching (`PATCH-POINT II1-b`) |
| `branch_select.py` | Target branch rule (`PATCH-POINT II1-a`) |
| `backport.py` | Orchestrator. The adapter parameter is `PATCH-POINT II1-c` (the AI chunk) |
| `graph.py` | LangGraph: `select_branches` -> `backport_each` -> `approval` (interrupt) |
| `schemas.py`, `state.py` | `BackportOutcome`, `BranchResult`, `PRRecord`, `BackportState` |
| `mcp_servers/` | Read-only FastMCP servers: Jira (`search_issues`, `get_issue`), Slack (`search_messages`, `get_thread`) |
| `fixtures/` | Six synthetic Jira tickets and three synthetic Slack threads |

## Run the tests

From `Practice/api`:

```bash
/private/tmp/claude-501/s/483049170369/scratchpad/venv312/bin/python -m pytest -q tests/issue_intel
```

Or with any Python 3.12 environment that has `langgraph`, `pydantic`, `mcp` and `pytest` installed. The tests need `git` on the PATH. They are fully offline. No database is used; SQLite, Chroma and FAISS are not used.

## Known gaps

- Only the first changed function in the fix is backported. Multi-function fixes are not covered.
- The regression test is ported by a regex rename of `compute_invoice_total` plus the import path. It is not a general test translator, so tests that use other fixtures or helpers would not port.
- On conflict, only the counterpart file is rewritten. The gate checks the ported regression test and the branch's full suite. It does not prove the adapted code is equivalent beyond that test.
- The full suite is not reclassified separately from the regression. If the regression fails, the suite is red as well.
- The classifier has no test for a case where the regression passes but the full suite fails (the existing legacy suite does not catch the bug, so the mixed case is not exercised).
- The adapter is a deterministic test double. The LLM adapter (II1-c) is not built yet.
- No persistence beyond the LangGraph checkpointer passed in by the caller. Production storage is PostgreSQL + `pgvector` (not yet wired).
