# Universal Help Bots (Track A) — Master Tracker

Unified live platform root: `excersices/Lab-project/Practice/`

## Mandatory New Bot Structure Rule (8 Dec 2026)
Every new **Track A (Universal Help Bot)** project MUST follow this single structure from day 1 — **never** create a Track A bot under `excersices/Capstone-Practice/` and never duplicate frontends:

1. **Bot Package:** `excersices/Lab-project/Practice/api/bots/<bot_slug>/` (all Python modules live inside `bots/<bot_slug>/`, using `bots.<bot_slug>.*` imports — zero `sys.path` hacks, zero top-level `app/`).
2. **Router & Shared Platform Core:** Expose `router` in `api/bots/<bot_slug>/router.py` via `core/streaming.py` + `core/bot_router.py` (`S2`/`S3`), add 1 line in `api/bots/__init__.py`, and register 1 entry in `app/src/config/bots.ts` (set `adminOps` ONLY on RAG bots).
3. **Database & Vector Persistence:** Strictly **PostgreSQL + `pgvector`** (`PostgresSaver` / `AsyncPostgresSaver`, `PostgresStore` / `AsyncPostgresStore`). Zero SQLite, ChromaDB, or FAISS. Offline tests use pure-Python `InMemory*` fakes (`InMemoryRunStore`, `MemorySaver`, `InMemoryStore`).
4. **Tests:** Place offline unit + SSE mount tests in `excersices/Lab-project/Practice/api/tests/<bot_slug>/` (include `__init__.py` and a locally scoped `conftest.py`).
5. **Dependencies & Docs:** Add any new Python dependencies directly to `excersices/Lab-project/Practice/requirements.txt` (needed for Docker `api/Dockerfile` and GitHub Actions CI) and keep a `README.md` + `TRACKER.md` inside `api/bots/<bot_slug>/`.

> **Interview sprint (9–12 Dec 2026):** the super-app subset (`doc-rag`, `agentic-rag`, `investment-committee`, `assistant`, shared eval gate) is tracked in `docs/interview-sprint/SUPER_APP_TRACKER.md`; the work-story bots `issue-intel` and `localizer` in `docs/interview-sprint/WORK_STORIES_TRACKER.md`. Update the rows below when a chunk is verified.

Status: `☐` not started · `◐` in progress · `☑` verified

## Track A — Universal Help Bot Suite (PostgreSQL + `pgvector` only)

| # | Project | Bot ID (`bots.ts`) | Package Folder | Status | Offline Tests | Notes |
|---|---|---|---|---|---|---|
| 1 | **P1** Trip Buddy | `trip-buddy` | `api/bots/trip_buddy/` | ◐ | 35 passed, 1 skipped | Live on Azure (`rg-trip-buddy`); awaiting `R5` eval + final `teardown` |
| 2 | **P3** NPS Analyst | `nps-analyst` | `api/bots/nps_analyst/` | ☑ | **86 passed** (84 unit + 2 SSE mount) | Done 8 Dec 2026; 10/10 parts verified + `followup.py` + `InMemoryRunStore` / `PostgresRunStore` |
| 3 | **P2** Finance Part 1 | `finance-agent` | `api/bots/finance_agent/` | ◐ | Turn 1 in progress | Turn 1: Non-AI foundation + AI Chunk 1 (`summariser`, `news_loop`, `rebalance_chat`) |
| 4 | **P11** Teams of Agents | `investment-committee` | `api/bots/investment_committee/` | ☑ | **6 passed** (313 total suite) | Ported in SA2: parallel seats, 2-round debate, confidence gate, devil/judge, HITL, Postgres audit |
| 5 | **P4** Production RAG | `doc-rag` | `api/bots/doc_rag/` | ☑ | **9 passed** (307 total suite) | Ported in SA1: pgvector + Postgres `TSVECTOR` RRF, PII/quarantine, reranker, cost, `/admin/ingest` |
| 6 | **P5** Agentic RAG | `agentic-rag` | `api/bots/agentic_rag/` | ☑ | **5 passed** (332 total suite) | Ported in SA4: reuses `doc_rag` retriever, grade->rewrite cap 2, fallback, wired to `assistant` |
| 7 | **P6** Deep Search | `deep-search` | `api/bots/deep_search/` | ☐ | — | Multi-hop iterative research & red-team hardening |
| 8 | **P12** Agentic RAG Finance | `finance-rag` | `api/bots/finance_rag/` | ☐ | — | Financial filings RAG on `pgvector` + RAGAS gates |
| 9 | **P22** ClaimSense | `claimsense` | `api/bots/claimsense/` | ☑ | **4 passed** (339 total suite) | Ported in SA7: RBAC from `get_current_user`, pre-LLM PII redaction, fraud/Decimal, HITL, wired to `assistant` |
| 10 | **P21** AI Tutor | `ai-tutor` | `api/bots/ai-tutor/` | ☐ | — | BM25 + `pgvector` rescue, Socratic tutor & RAGAS/tracing |
| 11 | **P7** Vendor Risk Assessor | `vendor-risk` | `api/bots/vendor_risk/` | ☐ | — | Final capstone: policy/web risk assessor + approval gate |
| 12 | **`S7`/`S8` Finale Supervisor** | `assistant` | `api/bots/assistant/` | ☑ | **14 passed** (327 total suite) | Built in SA3: `Command(goto=...)` over subgraphs, clarify branch, `("assistant", user_id)` memory, HITL passthrough |

> **Deferred Track B (build later in `excersices/Capstone-Practice/`):** `P10` (reasoning benchmarks), `P13` *(standalone CI eval CLI — pull scorecard concepts into P22/P7/P21)*, `P14` (adaptive learning cache design), `P15–P18` (inventory ACA/CI/CD infra labs), `P19` (auction outbox concurrency), `P20` (optional MCP blog writer), `P23` (Mini Cursor terminal CLI), and overlapping `P8`/`P9`.
