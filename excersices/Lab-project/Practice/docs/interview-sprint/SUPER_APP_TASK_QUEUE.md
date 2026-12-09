# Super App — Serial Task Queue (SA0–SA7)

Sequential execution plan for the **Super App** (`excersices/Lab-project/Practice/`), following `SUPER_APP_TRACKER.md`, `TRACKER.md`, `docs/PLATFORM.md`, and `AGENTS.md`.

Status: `☑` done · `◐` in progress · `☐` pending

| Step | Status | Summary | Verification |
|---|---|---|---|
| SA0 | ☑ | Baseline venv + `pytest -q api/tests` | 298 passed, 1 skipped |
| SA1 | ☑ | Port `p04-production-rag` → `api/bots/doc_rag` (`doc-rag`) | `pytest -q api/tests` (307 passed, 1 skipped) |
| SA2 | ☑ | Port `p11-teams-of-agents` → `api/bots/investment_committee` (`investment-committee`) | `pytest -q api/tests` (313 passed, 1 skipped) |
| SA3 | ☑ | Build `api/bots/assistant` (`assistant`) supervisor over subgraphs | `pytest -q api/tests` (327 passed, 1 skipped) |
| SA4 | ☑ | Port `p05-agentic-rag` → `api/bots/agentic_rag` (`agentic-rag`) + wire to `assistant` | `pytest -q api/tests` (332 passed, 1 skipped) |
| SA5 | ☑ | Port `p13-eval-harness-release-gate` → `api/evals/` + GH Actions `eval-gate` | `pytest -q api/tests` (335 passed, 1 skipped) + `GATE SHIP` |
| SA6 | ◐ | Register bots in `app/src/config/bots.ts` + `assistant` default + `npm run build` | `bots.ts` updated; `npm run build` not run (no Node/npm on Mac) |
| SA7 | ☑ | Port `p22-claimsense-claims-agent` → `api/bots/claimsense` (`claimsense`) + wire to `assistant` | `pytest -q api/tests` (339 passed, 1 skipped) |

---

## Step SA0 — ☑ Done
> You are working in the repo Scaler-AI-Infusion-Bootcamp. Read AGENTS.md, then
> excersices/Lab-project/Practice/docs/interview-sprint/SUPER_APP_TRACKER.md (this is your task list and rules),
> then excersices/Lab-project/Practice/TRACKER.md and docs/PLATFORM.md.
> I have an interview on Sat 12 Dec. You build by reusing reference code; I patch only the PATCH-POINTs.
> Start with chunk SA0 only. Tell me the machine/Python version, run the baseline tests, report counts, and stop.

## Step SA1 — ☑ Done
> Do chunk SA1 from SUPER_APP_TRACKER.md: port p04-production-rag into api/bots/doc_rag as bot id doc-rag. Read p04's code/README.md "Review pass" first. Keep: chunking, embeddings via core/llminfo.get_embeddings, hybrid retrieval (pgvector cosine + Postgres full-text) fused with RRF, rerank step, cited answer, tenant/ACL filter by user_id, cost tracking, POST /admin/ingest. Leave PATCH-POINTs SA1-a/b/c as described. Run pytest and stop.

## Step SA2 — ☑ Done
> Do chunk SA2: port p11-teams-of-agents committee into api/bots/investment_committee (bot id investment-committee). Keep chair/supervisor, parallel seats, debate, devil's-advocate judge, confidence-gated synthesis, HITL approval via interrupt() mapped through build_bot_router, audit trail in Postgres. Leave PATCH-POINTs SA2-a/b/c. Run pytest and stop.

## Step SA3 — ☑ Done
> Do chunk SA3: build api/bots/assistant (bot id assistant), a LangGraph supervisor. Classify intent with structured output (Pydantic: bot_id, confidence, reason) and route with Command(goto=...) to the trip-buddy, nps-analyst, doc-rag and investment-committee graphs added as subgraphs (reuse their builders; no copy-paste). Confidence below threshold → ask a clarifying question. user_id only from RunnableConfig. Per-user memory namespace ("assistant", user_id) in the Postgres store. Tests: routing table of 12 example messages with a fake LLM, clarify path, interrupt passthrough from a sub-bot. Leave PATCH-POINTs SA3-a/b. Run pytest and stop.

## Step SA4 — ☑ Done
> Do chunk SA4: port p05-agentic-rag into api/bots/agentic_rag (bot id agentic-rag), reusing the doc_rag retriever instead of p05's own store. Loop: retrieve → grade → (rewrite → retrieve) with a max of 2 retries → answer or "not enough evidence" fallback. Add it to the assistant router. Leave PATCH-POINTs SA4-a/b. Run pytest and stop.

## Step SA5 — ☑ Done
> Do chunk SA5: port p13's eval engine (dataset, runner, judge, scorecard, thresholds, gate with exit codes 0/1/2/3) into api/evals/ as a shared harness, plus thin adapters + 10-question golden sets for doc-rag and assistant routing. Add a GitHub Actions job eval-gate (workflow_dispatch + pull_request) that runs it offline with the fake LLM. Leave PATCH-POINTs SA5-a/b (rubric, thresholds). Run pytest and the gate locally and stop.

## Step SA6 — ◐ Bots registered (`npm run build` requires Node on target machine)
> Do chunk SA6: register doc-rag, agentic-rag, investment-committee and assistant in app/src/config/bots.ts (adminOps only on doc-rag), make assistant the default bot, and run npm run build in app/. Report results and stop.

## Step SA7 — ☑ Done
> Do chunk SA7: port p22-claimsense into api/bots/claimsense (bot id claimsense). Roles come only from Depends(get_current_user), never from request headers or LLM output. Keep the claim pipeline, the fraud/injection checks and the PII redaction step before any LLM call. Add it to the assistant router. Leave PATCH-POINTs SA7-a (role check) and SA7-b (PII redaction point). Run pytest and stop.
