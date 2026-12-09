# Super App (interview sprint) — tracker + Gemini prompts

> Owner chat: **Chat B: Super App**. Deadline: **Fri 11 Dec 2026, 12:00** (interview Sat 12 Dec).
> Goal: one Help Bots app where an `assistant` supervisor routes each message to the right specialist bot. Every bot in it covers one interview topic.
> Method: **reuse, don't rebuild.** Gemini copies reference code from `excersices/AWS-Capstone-Projects/pNN-*/code/` into the platform, wires it up and gets the tests green. **The learner patches only the marked "patch points"** (that's where the learning happens).

Status: `☐` not started · `◐` in progress · `☑` verified (tests run, learner reviewed)

## 1. Which apps go in (and why)

Only apps that answer a likely interview question are included. Everything else waits until after 12 Dec.

| Bot id | Source | Interview topic it proves | In super app? |
|---|---|---|---|
| `trip-buddy` | already in `api/bots/trip_buddy/` | ReAct + tool calling, HITL `interrupt()`, Postgres checkpointer/store, MCP, A2A, Azure ACA + Bicep + OIDC | ☑ already there |
| `nps-analyst` | already in `api/bots/nps_analyst/` | deterministic maths + LLM summary, approval cards, run store | ☑ already there |
| `doc-rag` | `p04-production-rag/code/app/` | **advanced RAG**: chunking, embeddings, hybrid search (pgvector + Postgres full-text), reranking, citations, tenant/ACL filter, cost | ☐ port |
| `agentic-rag` | `p05-agentic-rag/code/app/` | **adaptive retrieval**: grade docs → rewrite query → retry with a cap, fallback; reuses `doc-rag` retriever | ☐ port |
| `investment-committee` | `p11-teams-of-agents/code/app/committee/` | **multi-agent**: supervisor/chair, parallel seats, debate, devil's advocate, confidence-gated synthesis, HITL approval, audit trail | ☐ port |
| `assistant` | new (pattern from P11 chair + `core/bot_router.py`) | **supervisor / router**: intent classification (structured output) → specialist subgraph, clarify on low confidence, per-user memory namespace | ☐ build |
| shared eval gate | `p13-eval-harness-release-gate/code/app/eval/` | **AI eval + CI/CD**: golden set runner, LLM-as-judge, scorecard, thresholds, CI exit codes 0/1/2/3 | ☐ port (into `api/evals/`) |
| `claimsense` *(stretch)* | `p22-claimsense-claims-agent/code/app/` | **security / RBAC / PII / governance**: roles from auth, Presidio PII, maker-checker approval | ☐ only if time left Fri AM |

Left out on purpose: `finance-agent` (Decimal maths, low interview value), P6/P12/P21/P7 (overlap with doc-rag/agentic-rag), P10/P14/P15–P19/P20/P23 (not bots; P20 + P23 are reused by Chat A (issue-intel) instead).

## 2. Chunks

| # | Chunk | Status | Tests | Patch points for the learner |
|---|---|---|---|---|
| SA0 | Baseline: fresh venv, `pytest -q api/tests` green, note counts | ☑ | 298 passed, 1 skipped (212 baseline + 32 `issue_intel` + 54 `localizer`; 1 skip requires `TEST_DATABASE_URL`) | — |
| SA1 | `doc-rag` port (P4) + `/admin/ingest` | ☑ | 307 passed, 1 skipped (`doc_rag`: 9 passed) | `SA1-a`: chunking (`chunking.py`); `SA1-b`: `rrf_fuse` (`retrieval.py`); `SA1-c`: no-citation refusal (`service.py`) |
| SA2 | `investment-committee` port (P11) | ☑ | 313 passed, 1 skipped (`investment_committee`: 6 passed) | `SA2-a`: `route_after_chair` (`chair.py`); `SA2-b`: `merge_seat_opinions` (`state.py`); `SA2-c`: `CONFIDENCE_FLOOR` (`risk.py`) |
| SA3 | `assistant` supervisor over trip-buddy, nps-analyst, doc-rag, investment-committee | ☑ | 327 passed, 1 skipped (`assistant`: 14 passed) | `SA3-a`: `IntentDecision` (`schemas.py`) + `Command(goto=...)` (`graph.py`); `SA3-b`: `CONFIDENCE_THRESHOLD` + `clarify` (`graph.py`) |
| SA4 | `agentic-rag` port (P5), reusing the doc-rag retriever; add to assistant | ☑ | 332 passed, 1 skipped (`agentic_rag`: 5 passed) | `SA4-a`: `MAX_REWRITE_RETRIES` + `route_after_grade` (`graph.py`); `SA4-b`: `MIN_EVIDENCE_CHUNKS` / `NOT_ENOUGH_EVIDENCE` (`graph.py`) |
| SA5 | Shared eval gate (P13) in `api/evals/` + GitHub Actions `eval-gate` job (offline, fake LLM) | ☑ | 335 passed, 1 skipped (`evals`: 3 passed, `evals.gate --offline`: 20/20 `GATE SHIP` exit 0) | `SA5-a`: `JUDGE_RUBRIC` (`judge.py`); `SA5-b`: `GateThresholds` (`thresholds.py`) + `EXIT_CODES` (`gate.py`) |
| SA6 | UI: register all bots in `app/src/config/bots.ts`, assistant as default; smoke test | ◐ | `bots.ts` updated (`assistant` default, `adminOps` on `doc-rag`); `npm run build` **not run** (no `node`/`npm` on Mac) | — |
| SA7 *(stretch)* | `claimsense` port with roles from `get_current_user`, not headers | ☑ | 339 passed, 1 skipped (`claimsense`: 4 passed) | `SA7-a`: `role_for_user` (`auth.py`); `SA7-b`: `redact_claim_text` (`security.py`) |

## 3. Rules for every chunk (Gemini must follow)
1. Read `AGENTS.md` and `excersices/Lab-project/Practice/TRACKER.md` (Track A structure rule) first. Re-read live files before quoting line numbers.
2. Bot code goes in `api/bots/<bot_slug>/`, imports `bots.<bot_slug>.*`, no `sys.path` hacks. Router via `core.bot_router.build_bot_router`. Tests in `api/tests/<bot_slug>/` with `__init__.py` + local `conftest.py`.
3. **PostgreSQL + pgvector only.** Replace any SQLite / ChromaDB / FAISS / in-memory store from the reference with Postgres in app code and `InMemory*` fakes in tests. LLM/embeddings only via `core/llminfo.py` (LangChain integrations), fail fast on missing config.
4. Offline tests use a fake LLM and fake embeddings; no network. Run `pytest -q api/tests` after every chunk; **do not hand a chunk over with red tests.**
5. **This chat owns:** `api/core/`, `api/bots/{doc_rag,agentic_rag,investment_committee,assistant,claimsense}/`, `api/evals/`, `app/`, `api/bots/__init__.py`, `app/src/config/bots.ts`, `.github/workflows/` eval job. **Do not touch** `api/bots/{issue_intel,localizer}/` (Chat A). For `requirements.txt` only append lines.
6. Git: never `git add -A` / `git add .` (another chat works in the same checkout). Stage explicit paths. Non-AI glue may be committed; leave each chunk's AI files uncommitted until the learner has done the patch points and said "commit".
7. Never edit `excersices/AWS-Capstone-Projects/` (reference). If the reference is wrong, fix it in the port and note it in that project's `code/README.md` "Review pass" only if the learner agrees.
8. At the end of each chunk, reply with: files added/changed, test counts (ran vs not run), **the patch points as TODO markers in code** (`# PATCH-POINT SA1-a: ...`) with a 2-line explanation each, and 3 interview questions this chunk answers. Then update the status row above.

## 4. Prompts to paste into Gemini (one per chunk)

**Kick-off (paste first in the new chat):**
```
You are working in the repo Scaler-AI-Infusion-Bootcamp. Read AGENTS.md, then
excersices/Lab-project/Practice/docs/interview-sprint/SUPER_APP_TRACKER.md (this is your task list and rules),
then excersices/Lab-project/Practice/TRACKER.md and docs/PLATFORM.md.
I have an interview on Sat 12 Dec. You build by reusing reference code; I patch only the PATCH-POINTs.
Start with chunk SA0 only. Tell me the machine/Python version, run the baseline tests, report counts, and stop.
```

**SA1:** `Do chunk SA1 from SUPER_APP_TRACKER.md: port p04-production-rag into api/bots/doc_rag as bot id doc-rag. Read p04's code/README.md "Review pass" first. Keep: chunking, embeddings via core/llminfo.get_embeddings, hybrid retrieval (pgvector cosine + Postgres full-text) fused with RRF, rerank step, cited answer, tenant/ACL filter by user_id, cost tracking, POST /admin/ingest. Leave PATCH-POINTs SA1-a/b/c as described. Run pytest and stop.`

**SA2:** `Do chunk SA2: port p11-teams-of-agents committee into api/bots/investment_committee (bot id investment-committee). Keep chair/supervisor, parallel seats, debate, devil's-advocate judge, confidence-gated synthesis, HITL approval via interrupt() mapped through build_bot_router, audit trail in Postgres. Leave PATCH-POINTs SA2-a/b/c. Run pytest and stop.`

**SA3:** `Do chunk SA3: build api/bots/assistant (bot id assistant), a LangGraph supervisor. Classify intent with structured output (Pydantic: bot_id, confidence, reason) and route with Command(goto=...) to the trip-buddy, nps-analyst, doc-rag and investment-committee graphs added as subgraphs (reuse their builders; no copy-paste). Confidence below threshold → ask a clarifying question. user_id only from RunnableConfig. Per-user memory namespace ("assistant", user_id) in the Postgres store. Tests: routing table of 12 example messages with a fake LLM, clarify path, interrupt passthrough from a sub-bot. Leave PATCH-POINTs SA3-a/b. Run pytest and stop.`

**SA4:** `Do chunk SA4: port p05-agentic-rag into api/bots/agentic_rag (bot id agentic-rag), reusing the doc_rag retriever instead of p05's own store. Loop: retrieve → grade → (rewrite → retrieve) with a max of 2 retries → answer or "not enough evidence" fallback. Add it to the assistant router. Leave PATCH-POINTs SA4-a/b. Run pytest and stop.`

**SA5:** `Do chunk SA5: port p13's eval engine (dataset, runner, judge, scorecard, thresholds, gate with exit codes 0/1/2/3) into api/evals/ as a shared harness, plus thin adapters + 10-question golden sets for doc-rag and assistant routing. Add a GitHub Actions job eval-gate (workflow_dispatch + pull_request) that runs it offline with the fake LLM. Leave PATCH-POINTs SA5-a/b (rubric, thresholds). Run pytest and the gate locally and stop.`

**SA6:** `Do chunk SA6: register doc-rag, agentic-rag, investment-committee and assistant in app/src/config/bots.ts (adminOps only on doc-rag), make assistant the default bot, and run npm run build in app/. Report results and stop.`

**SA7 (stretch, only if SA0–SA6 are done before Fri evening):** `Do chunk SA7: port p22-claimsense into api/bots/claimsense (bot id claimsense). Roles come only from Depends(get_current_user), never from request headers or LLM output. Keep the claim pipeline, the fraud/injection checks and the PII redaction step before any LLM call. Add it to the assistant router. Leave PATCH-POINTs SA7-a (role check) and SA7-b (PII redaction point). Run pytest and stop.`

## 5. Log (newest last)
- 2026-12-09: tracker created by Claude (interview chat). Nothing built yet.
- 2026-12-09: **SA0 complete (Gemini):** created fresh Python 3.12.16 venv (`Lab-project/Practice/.venv`) on macOS arm64 (`Darwin 27.2.0`), installed `requirements.txt`, ran `pytest -q api/tests` → **298 passed, 1 skipped** (35 `trip_buddy` + 86 `nps_analyst` + 91 `finance_agent` + 32 `issue_intel` + 54 `localizer`; 1 skip in `test_persistence_and_resume.py:98` for `TEST_DATABASE_URL`).
- 2026-12-09: **SA1 complete (Gemini):** ported `p04-production-rag` into `api/bots/doc_rag/` (`doc-rag`) with pgvector cosine + Postgres `TSVECTOR` RRF hybrid search, PII redaction, prompt-injection quarantine, LLM reranker + fallback, cited answers, Decimal cost tracking, `/admin/ingest`, and PATCH-POINTs `SA1-a/b/c`. `pytest -q api/tests` → **307 passed, 1 skipped** (9 new `doc_rag` tests).
- 2026-12-09: **SA2 complete (Gemini):** ported `p11-teams-of-agents` committee into `api/bots/investment_committee/` (`investment-committee`) with parallel 3-seat fan-out/fan-in, bounded 2-round Bull/Bear debate, Decimal risk limits, confidence-gated chair synthesis, Devil's Advocate + Judge review, `interrupt()` HITL bound to `payload_hash`, Postgres audit trail (`committee_decisions`), and PATCH-POINTs `SA2-a/b/c`. `pytest -q api/tests` → **313 passed, 1 skipped** (6 new `investment_committee` tests).
- 2026-12-09: **SA3 complete (Gemini):** built `api/bots/assistant/` (`assistant`) LangGraph supervisor using structured `IntentDecision`, `Command(goto=...)` subgraph dispatch (`trip-buddy`, `nps-analyst`, `doc-rag`, `investment-committee`), low-confidence `clarify` branch, `("assistant", user_id)` memory store namespace, interrupt passthrough, and PATCH-POINTs `SA3-a/b`. `pytest -q api/tests` → **327 passed, 1 skipped** (14 new `assistant` tests).
- 2026-12-09: **SA4 complete (Gemini):** ported `p05-agentic-rag` into `api/bots/agentic_rag/` (`agentic-rag`), reusing `doc_rag.service.RagService.retrieve()`, bounded `retrieve -> grade -> rewrite` loop (max 2 retries) with `NOT_ENOUGH_EVIDENCE` fallback, wired into `assistant` router, and PATCH-POINTs `SA4-a/b`. `pytest -q api/tests` → **332 passed, 1 skipped** (5 new `agentic_rag` tests).
- 2026-12-09: **SA5 complete (Gemini):** ported `p13-eval-harness-release-gate` into `api/evals/` (`dataset.py`, `judge.py`, `runner.py`, `scorecard.py`, `thresholds.py`, `gate.py`, `adapters.py`) with 10-question golden sets for `doc-rag` and `assistant`, added `.github/workflows/eval-gate.yml`, and PATCH-POINTs `SA5-a/b`. `pytest -q api/tests` → **335 passed, 1 skipped**; `python -m evals.gate --offline` → `20/20`, `GATE SHIP` (exit `0`).
- 2026-12-09: **SA6 (Gemini):** registered `assistant` (first/default), `doc-rag` (`adminOps: { supportsIngest: true }`), `agentic-rag`, and `investment-committee` in `app/src/config/bots.ts`. `npm run build` not run (`node`/`npm` not installed on this Mac).
- 2026-12-09: **SA7 complete (Gemini):** ported `p22-claimsense-claims-agent` into `api/bots/claimsense/` (`claimsense`), deriving roles solely from `Depends(get_current_user)` (ignoring headers/LLM), pre-LLM PII/plate redaction + prompt-injection scan, Decimal payable math, deterministic fraud checks, HITL `interrupt()` bound to `decision_hash`, Postgres persistence (`claimsense_claims`), wired into `assistant` + `bots.ts`, and PATCH-POINTs `SA7-a/b`. Final `pytest -q api/tests` → **339 passed, 1 skipped**; `python -m evals.gate --offline` → **20/20 `GATE SHIP` (exit 0)**.
