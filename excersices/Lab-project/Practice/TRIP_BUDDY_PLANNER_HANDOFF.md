# Trip Buddy — Deep Technical Planner & Model Handoff

> **Purpose:** Self-contained technical specification, codebase audit, database state, phased roadmap (Phases 0–6), senior interview quality bar, and prompt playbook so **any** model (Claude Opus, Gemini, GPT, …) can take over tutoring and reviewing Trip Buddy at senior quality, with no re-onboarding, no lost invariants, and no broken assumptions.
>
> **Model rotation:** Claude Opus worked on this project 21–23 Nov 2026; Gemini takes over from Monday 23 Nov 2026. Whoever is working **must** update §10 (Session Log) and §8 (Git snapshot) before handing over (see §1, guardrail 7).
>
> **Last verified:** 23 Nov 2026 (Phase 0 fixes + Phase 1 RAG ingestion/eval code committed in `c6757fb`; **Phase 2 code (`payload_hash`, `AsyncPostgresStore`, `AsyncPostgresSaver` lifespan) completed, verified via `py_compile` & runtime node/hash checks, and committed in `e69d5d4`**; Phase 3 warm-up complete and ready for **Sub-Stage 3A (`core/llminfo.py` + `bots/trip_buddy/tools.py`)**).

---

## 1. Operating Protocol & Guardrails for the Taking-Over Model

Trip Buddy is **not a turnkey product**—it is the learner's hands-on rehearsal project before building **Project A (Issue Intelligence)**, **Project B (Supervisor Agent)**, and an **AI Tutor** (`neuralascent.top`), targeting interview readiness by **10 Feb 2027**.

### Hard Guardrails (MUST OBEY)
1. **Tutor Mode Only — NEVER edit `Practice/api/**/*.py` directly** unless the learner explicitly writes `"edit it for me"` or `"fix this file directly"`. The learner writes all backend Python code by hand to build muscle memory and fluency for interviews.
2. **Mandatory 4-Part Teaching Format** (explicitly requested by the learner for every new file or non-trivial change):
   - **A. Architectural "Why" & Failure Modes:** Concise engineering rationale—why this pattern exists, what breaks in production without it, and how to explain the tradeoff in an interview.
   - **B. Pseudocode + Key Terminologies:** Exact imports, class/function signatures, types, SQL/LangGraph data flow, and Python idioms.
   - **C. Collapsible Reference Card:** Always place complete, production-grade idiomatic Python inside a `<details>` card so the learner can think first, inspect Python style/idioms, and type it manually:
     ```markdown
     <details>
     <summary><b>Click to reveal Python reference code for <code>...</code></b></summary>
     ...
     </details>
     ```
   - **D. Verification & Adversarial Edge Cases:** Exact commands to run, expected DB/UI/HTTP outputs, and failure modes to test deliberately.
3. **6-Axis Review Protocol & Evidence Ledger:** Whenever the learner asks you to check/review files, read the live files first and audit across all 6 axes:
   1. **Syntax & Runtime:** `py_compile`, module imports, URL construction, f-string quotes, SQL column/attribute spelling.
   2. **Async & Event-Loop Safety:** No blocking sleep/HTTP inside `async def` generators without offloading; proper FastAPI SSE streaming and connection/session closing.
   3. **SQLAlchemy 2.0 / PostgreSQL / `pgvector` Integrity:** Exact match between ORM `Mapped[...]` types/column names and PostgreSQL DDL, `vector(768)` dimensions, `tsvector`/`GIN`/`HNSW` index usage, session commit/close safety.
   4. **LangGraph Semantics:** `State` typing (`TypedDict`), `interrupt()` pause/resume re-execution idempotency (no side-effecting DB writes *above* `interrupt()`), checkpointer persistence, conditional edges, `Command(resume=...)`.
   5. **Security & Isolation Invariants:**
      - `user_id` comes **ONLY** from `X-User-Id` header -> FastAPI `Depends(get_current_user)` -> `RunnableConfig["configurable"]["user_id"]`. The LLM **never** chooses or accepts `user_id` as a parameter.
      - Every `user_memories` and `bookings` query filters `WHERE user_id = :uid` in SQL **before** vector ranking.
      - Booking executes **only** the exact approved payload (`payload_hash` bound in Phase 2), never a fresh LLM regeneration.
   6. **`AGENTS.md` / `CLAUDE.md` Compliance:**
      - **ONLY LangChain / LangGraph integrations** (`AzureOpenAIEmbeddings`, `ChatAnthropic`, `AzureChatOpenAI`, `ChatOpenAI`, `StateGraph`, `interrupt()`, `Command`, `@tool`) for ALL LLM and embedding calls—**NEVER** raw `httpx` or `requests` for LLM/embedding endpoints.
      - Keep helper names provider/model-agnostic (`get_embeddings`, `get_llm`, `enquire_llm`) centralized in `api/core/llminfo.py`.
      - **Fail fast** (`raise ValueError(...)`) on missing credentials/endpoints—**NEVER** return silent hardcoded fallback strings.
   - **End every review with an Evidence Ledger** separating: **Ran & Passed**, **Read Statically**, and **Untested / Needs Live Check**.
4. **Strict Anti-Hallucination & Fresh-Read Rule:** Never rely on stale line numbers or assumed file contents; re-read target files before quoting line numbers or flagging defects. Never read, print, or commit secret values from `.env` (inspect key names or URL path suffixes only).
5. **Azure Pragmatism (`AZURE_REPLACEMENTS.md`):** Use `AZURE_REPLACEMENTS.md` as guidance, not a mandatory checklist. Reject unnecessary complexity (no AKS, no APIM, no Azure AI Search when `pgvector` + FTS fits, no 24/7 Managed Compute HuggingFace VMs).
6. **Senior Quality Bar (6+ yrs Python GenAI/ML, India, product companies and GCCs, Azure agentic roles):** A feature is **not done** when it merely works on the happy path. It is done only when **all** of these hold:
   - **Tested:** at least one pytest test that runs offline with a fake or stubbed LLM and embeddings. No network is needed in tests.
   - **Measured:** has a number the learner can quote in an interview (Recall@3, faithfulness %, p95 latency, ₹ per plan, time to first token).
   - **Failure-moded:** the learner can name what breaks (restart, double click, cross-user access, bad LLM output, provider timeout) and how the code handles it.
   - **Explained:** a 3–6 line design-decision note (ADR) exists in `Practice/docs/adr/` whenever a real tradeoff was made.
   - Every review **must** cover features **and** tests, evals, security, cost, latency, and observability. Push the learner on "how do you know it works?" and "what does it cost?". Those questions decide senior interviews.
7. **Session-End Handoff Protocol (mandatory for every model, every session):** Before the session ends or the model changes:
   1. Append a dated entry to **§10 Session Log**: what changed, what was verified (ran vs read), what is next, and open questions.
   2. Mark finished items in §4 with `✅ Fixed (date)` and keep the line references current. Re-read the files; never guess.
   3. Update §8 (git snapshot) and the Progress line in `CLAUDE.md`.
   4. Confirm that no secret values from `.env` appear in any markdown file.
8. **Instruction files:** `AGENTS.md` (repo root) is the **model-agnostic** source of truth for rules. `CLAUDE.md` (Claude) and `GEMINI.md` (Gemini) point to it and to this file. If these files ever disagree, this handoff plus `AGENTS.md` win. Fix the drift in the same session.

---

## 2. Verified Local Environment & Tooling (Windows 11: Office Machine + Second Checkout)

| Dimension | Verified Reality (Do NOT suggest incompatible alternatives) |
|---|---|
| **OS & Shell** | Native **Windows 11**, PowerShell. **NO WSL** and **NO Docker** on this office machine (Docker/compose testing happens later on the learner's personal PC or via `az acr build`). |
| **Network Constraints** | **DeepInfra is blocked** by corporate network policy. Use **Azure AI Foundry** (`text-embedding-3-small` + Claude Haiku) for all embeddings and LLM calls. |
| **Python Virtual Env** | **CRITICAL — two venvs exist!** Always use **`excersices\Lab-project\Practice\.venv`** (Python 3.14), NOT the repo-root `.venv`. |
| **Installed Packages (`Practice\.venv`)** | `fastapi 0.165.0`, `uvicorn 0.54.0`, `SQLAlchemy 2.1.9`, `psycopg 3.3.9`, `pgvector 0.5.1`, `langgraph 1.2.22`, `langgraph-checkpoint 4.3.2`, `langchain-core 1.8.4`, `langchain-openai 1.8.5`, `langchain-anthropic 1.7.12`, `openai 3.57.0`, `anthropic 2.11.0`, `python-dotenv 1.2.4`, `httpx 0.28.1`. |
| **PostgreSQL Server** | **Portable PostgreSQL 18.7** (x64 Windows) running on **`127.0.0.1:5433`** (NOTE: port **`5433`**, NOT `5432`; older system Postgres was shut down after backup/restore). **`pgvector 0.8.6`** is installed and enabled in database `trip_buddy`. |
| **Connect via `psql`** | `psql -h 127.0.0.1 -p 5433 -U postgres -d trip_buddy` (always specify `-d trip_buddy`, NOT `-d postgres`). |
| **Start Backend** | From `excersices\Lab-project\Practice\api`: `..\.venv\Scripts\uvicorn main:app --reload --port 8000` |
| **Start Frontend** | From `excersices\Lab-project\Practice\app`: `npm run dev` -> `http://localhost:5173`. `app/.env.development` already sets `VITE_USE_MOCK=false` and `VITE_API_PROXY_TARGET=http://localhost:8000`. |
| **Agent Sandbox Rule** | Standard sandbox blocks TCP to `127.0.0.1:5433` and Azure. Run `py_compile` / offline imports sandboxed; use `BypassSandbox: true` only for isolated DB/Azure verification scripts. |
| **Second checkout (seen 21 Nov 2026)** | `C:\Users\balaj\Documents\Scaler-AI-Infusion-Bootcamp`, native Windows, system Python **3.13**. It has **no** `Practice\.venv`, and Postgres was not checked. On this machine, create the venv first: `python -m venv excersices\Lab-project\Practice\.venv`, then `pip install -r excersices\Lab-project\Practice\requirements.txt`. Then confirm Postgres on port 5433 and `.env` before any live test. **Always ask the learner which machine they are on.** |
| **Stale note in `CLAUDE.md`** | The `CLAUDE.md` Layout section's mention of WSL and DeepInfra describes the **old bootcamp sessions** (Session 1/2). Trip Buddy uses native Windows and Azure AI Foundry, per this table. |

### Verification Commands (Run from Repo Root Unless Noted)
```powershell
# 1. Syntax check all 9 Python backend files (runs inside sandbox)
& .\excersices\Lab-project\Practice\.venv\Scripts\python.exe -m py_compile excersices\Lab-project\Practice\api\main.py excersices\Lab-project\Practice\api\core\users.py excersices\Lab-project\Practice\api\core\sse.py excersices\Lab-project\Practice\api\core\llminfo.py excersices\Lab-project\Practice\api\bots\__init__.py excersices\Lab-project\Practice\api\bots\trip_buddy\store.py excersices\Lab-project\Practice\api\bots\trip_buddy\rag.py excersices\Lab-project\Practice\api\bots\trip_buddy\graph.py excersices\Lab-project\Practice\api\bots\trip_buddy\router.py

# 2. Graph topology & import smoke test (from excersices\Lab-project\Practice\api)
..\.venv\Scripts\python.exe -c "import bots.trip_buddy.graph as g; print(list(g.trip_graph.get_graph().nodes))"
```

### Root `.env` Keys Present (Key Names & Verified URL Shapes Only — NEVER Print Values)
- `DATABASE_URL` — `postgresql+psycopg://postgres:***@127.0.0.1:5433/trip_buddy`
- `AZURE_OPENAI_ENDPOINT` — base domain only (URL path is `/`)
- `AZURE_OPENAI_EMBED_DEPLOYMENT` — `text-embedding-3-small`
- `AZURE_HAIKU_ENDPOINT` — ends with **`/anthropic/v1/messages`** *(CRITICAL: `ChatAnthropic` appends `/v1/messages` automatically, so strip `/v1/messages` before passing as `base_url`!)*
- `AZURE_HAIKU_MODEL_NAME`
- `AZURE_API_KEY`
- `LANGSMITH_API_KEY`, `LANGSMITH_TRACING`, `LANGSMITH_PROJECT`
- `ADMIN_API_KEY` — required by `require_admin` dependency on `POST /api/bots/trip-buddy/admin/ingest`
- *(Legacy unused keys also in `.env`: `AWS_BEARER_TOKEN_BEDROCK_*`, `DEEPINFRA_*` — ignore for Trip Buddy.)*

---

## 3. Verified PostgreSQL Schema & Live Data State (`trip_buddy` on `127.0.0.1:5433`)

Verified against live server (`PostgreSQL 18.7`, `vector 0.8.6`) on 20 Nov 2026:

| Table | Rows | Columns & Constraints | Indexes & Notes |
|---|---|---|---|
| `users` | **3** | `user_id UUID PK DEFAULT gen_random_uuid()`, `display_name TEXT NOT NULL`, `has_prefs BOOLEAN NOT NULL DEFAULT FALSE`, `prefs JSONB`, `created_at TIMESTAMPTZ DEFAULT now()` | Seeded: `Asha (has preferences)` (`t`), `Ravi (has preferences)` (`t`), `New user (no preferences)` (`f`). *(Note: `has_prefs` is still used by Milestone 3a/3b `load_memory`; later can derive directly from `prefs IS NOT NULL` or LangGraph Store.)* |
| `places` | **10** | `place_id TEXT PK`, `name TEXT NOT NULL`, `trip_type TEXT NOT NULL`, `state TEXT NOT NULL`, `best_months TEXT NOT NULL` | `GOA`, `GOKARNA`, `PONDY`, `COORG`, `OOTY`, `MANALI`, `HAMPI`, `JAIPUR`, `RISHIKESH`, `DANDELI`. |
| `stays` | **20** | `stay_id SERIAL PK`, `place_id TEXT FK -> places`, `stay_name TEXT NOT NULL`, `room_price_per_night INTEGER NOT NULL` | 2 tiers per place (standard + cheaper budget stay). |
| `costs` | **10** | `place_id TEXT PK FK -> places`, `travel_mode TEXT NOT NULL`, `travel_cost_per_person INTEGER NOT NULL`, `daily_spend_per_person INTEGER NOT NULL` | 1 cost row per destination. |
| `bookings` | **0** | `booking_id UUID PK DEFAULT gen_random_uuid()`, `user_id UUID FK -> users`, `place_id TEXT FK -> places`, `stay_id INTEGER FK -> stays`, `stay_name TEXT NOT NULL`, `nights INTEGER NOT NULL`, `people INTEGER NOT NULL`, `total_per_person INTEGER NOT NULL`, `status TEXT DEFAULT 'confirmed'`, `created_at TIMESTAMPTZ` | `payload_hash TEXT` will be added in Phase 2. |
| `travel_tips` | **19** | `doc_id TEXT PK`, `place_id TEXT FK -> places NULL`, `topic TEXT NOT NULL`, `content TEXT NOT NULL`, `embedding vector(768)`, `tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED` | HNSW (`vector_cosine_ops`) on `embedding`; GIN on `tsv`. **All 19 rows currently have `embedding IS NULL` (19 unembedded / 19 total).** First live query triggers `index_unembedded_trips()` to batch-embed via Azure `text-embedding-3-small` (`dimensions=768`). |
| `user_memories` | **0** | `memory_id UUID PK DEFAULT gen_random_uuid()`, `user_id UUID FK -> users`, `content TEXT NOT NULL`, `embedding vector(768)`, `created_at TIMESTAMPTZ` | B-tree on `user_id`; HNSW (`vector_cosine_ops`) on `embedding`. |

*(Enterprise DB-to-Vector Design Note: Raw documents are inserted into `travel_tips` with `embedding = NULL`—never hardcoded in Python arrays. `index_unembedded_trips()` queries `WHERE embedding IS NULL`, vectorizes pending rows via `get_embeddings()`, and writes vectors back to Postgres. Hybrid search combines `pgvector` cosine distance `<=>` + PostgreSQL FTS `ts_rank(tsv, ts_query)` merged via Reciprocal Rank Fusion `1 / (60 + rank)`.)*

---

## 4. Complete Codebase Inventory & Verified Defect List

### Historical File Inventory (as of 23 Nov 2026; superseded by the static inventory below)

| File | Lines | Responsibility | Status |
|---|---|---|---|
| `Practice/api/main.py` | 57 | FastAPI app, Windows `WindowsSelectorEventLoopPolicy`, `lifespan` with shared `AsyncConnectionPool` + `AsyncPostgresSaver` + `AsyncPostgresStore`, `/api/health`, `/api/users`, mounts `BOTS` | **Phase 2 Done (`e69d5d4`)** |
| `Practice/api/bots/__init__.py` | 7 | Bot registry `[('trip-buddy', trip_buddy_router)]` | Working |
| `Practice/api/core/sse.py` | 5 | `sse(event)` -> `"data: {json}\n\n"` (`ensure_ascii=False`) | Working |
| `Practice/api/core/users.py` | 87 | SQLAlchemy `engine`/`SessionLocal`/`Base`/`User`, `get_db`, `list_users`, `get_current_user`, `require_admin`, `save_user_prefs` | Phase 0 & 1 Done (`override=True` + `require_admin`) |
| `Practice/api/core/llminfo.py` | 46 | Centralized Azure AI Foundry factories: `get_embeddings()` (`AzureOpenAIEmbeddings`) & `enquire_llm()` (`ChatAnthropic`) | Phase 0 Done; **`get_llm(max_tokens=500)` next in Phase 3 (Sub-Stage 3A)** |
| `Practice/api/bots/trip_buddy/store.py` | 151 | `Booking`/`Place`/`Stay`/`Cost` ORM models, `computer_payload_hash`, `find_place_in_message`, `build_plan_from_db`, `save_booking` (`hmac.compare_digest`) | **Phase 0 & 2 Done (`e69d5d4`)** |
| `Practice/api/bots/trip_buddy/rag.py` | 165 | `TravelTip`/`UserMemory` ORM (`Vector(768)`, `TSVECTOR`), `embed_texts`, `ingest_pending_tips` (locked batches), `search_travel_tips` (RRF), `search_user_memories`, `save_user_memory` | Phase 0 & 1 Done (clean imports + batched ingest + CLI `__main__`) |
| `Practice/api/bots/trip_buddy/graph.py` | 232 | `build_trip_graph(checkpointer, store)` factory, 5 `async def` nodes (`load_memory → onboarding → planner → approval → book_trip`), `BaseStore` injection for `("prefs", uid)` & `("memories", uid)`, `asyncio.to_thread` | **Phase 0 & 2 Done (`e69d5d4`)**; **ReAct `ToolNode` loop next in Phase 3 (Sub-Stage 3B)** |
| `Practice/api/bots/trip_buddy/router.py` | 133 | `POST /chat`, `POST /resume` (reading `request.app.state.trip_graph`), and `POST /admin/ingest` (`require_admin`) | **Phase 0, 1 & 2 Done (`e69d5d4`)**; **`stream_mode=["messages", "updates"]` next in Phase 3 (Sub-Stage 3B)** |
| `Practice/api/bots/trip_buddy/eval_rag.py` | 98 | 18-case Vector-only vs Keyword-only vs Hybrid RRF `Recall@3` & `MRR@3` benchmark | Phase 1 Done (verified via `py_compile` & mock run) |
| `Practice/api/bots/trip_buddy/tools.py` | — | 5 LangChain `@tool` functions (`get_weather` via Open-Meteo, `lookup_destination`, `search_stays`, `compute_trip_cost`, `search_travel_tips_tool`) + `TOOLS` | **NEXT TO CREATE in Phase 3 (Sub-Stage 3A)** |
| `Practice/requirements.txt` | 12 | Python dependency list (`uvicorn[standard]`, `psycopg[binary]`, `langgraph-checkpoint-postgres`, `psycopg-pool`, `httpx`) | Phase 0 & Phase 2 deps listed *(run `pip install langgraph-checkpoint-postgres psycopg-pool` into `.venv` on target machine if missing)* |
| `Practice/app/` (React + TS + Vite) | — | UI (`types.ts`, `httpClient.ts`, `mockClient.ts`, `UserContext.tsx`, `useChat.ts`, `InterruptCard.tsx`, `SetupPanel.tsx`, `TracePanel.tsx`) | Updated in `1e20a06`; `VITE_USE_MOCK=false` |

### Current API and deployment inventory (static read, 30 Nov 2026)

| File | Lines | Current responsibility/status |
|---|---:|---|
| `Practice/api/main.py` | 97 | Postgres checkpointer/store lifespan, MCP bootstrap, health/users, router mounting; read statically. |
| `Practice/api/bots/__init__.py` | 7 | Trip Buddy router registry. |
| `Practice/api/core/sse.py` | 5 | SSE event formatter. |
| `Practice/api/core/users.py` | 87 | User/session helpers and development `X-Admin-Key` guard; Entra ID is still Phase 6c. |
| `Practice/api/core/llminfo.py` | 74 | Cached LLM factory, 30-second timeout, two retries, and text-block extraction; C8 truncation/usage handling remains unverified. |
| `Practice/api/bots/trip_buddy/store.py` | 153 | Booking payload hashing and persistence; inspected ORM has no unique constraint on `payload_hash`. |
| `Practice/api/bots/trip_buddy/rag.py` | 165 | Locked batch ingest and hybrid retrieval; the `+0.02` place boost remains (C5). |
| `Practice/api/bots/trip_buddy/graph.py` | 492 | Structured request extraction, ReAct `ToolNode`, citation sanitizer, bounded replans, MCP tool allow-list, A2A client. |
| `Practice/api/bots/trip_buddy/router.py` | 192 | Message/update SSE, generic error response, admin ingest, interrupt check; thread-owner map is process-local. |
| `Practice/api/bots/trip_buddy/tools.py` | 196 | Weather, destination, stay, cost, and RAG tools. |
| `Practice/api/bots/trip_buddy/eval_rag.py` | 98 | Retrieval scorecard; not run in this session. |
| `Practice/api/bots/trip_buddy/eval_generation.py` | 172 | Five-case faithfulness/citation/injection scorecard; not run in this session. |
| `Practice/api/mcp_tools/server.py` | 152 | FastMCP tools and PostgreSQL resources. |
| `Practice/api/booking_agent/main.py` | 160 | A2A Agent Card, auth, price/hash checks, sequential replay lookup; concurrent replay is not atomic. |
| `Practice/api/tests/test_trip_buddy.py` | 151 | Nine deterministic tests are present; not run in this documentation session. |
| `Practice/api/Dockerfile` | 26 | Shared API/MCP/booking-agent image at the path used by Compose; Docker build not run. |
| `Practice/requirements.txt` | 15 | Current backend/MCP/pytest dependencies. |

| `Practice/infra/main.bicep` | 570 | ACR, Log Analytics + App Insights, Key Vault (RBAC), PG 16 Flexible Server (`vector`, SSL, `trip_buddy` DB), ACA env + `mcp-tools`/`booking-agent`/`api`/`web` (min 0 replicas, UAMI AcrPull). PG child resources chained to avoid `ServerIsBusy`. `az bicep build` not run (no `az` on the Mac). |
| `Practice/infra/main.bicepparam.example` | 26 | Placeholders only. |
| `Practice/infra/README.md` | 132 | Budget alert, OIDC app + federated credential, secret/var names, `pg_dump`/`psql` migration, workflow actions, known limits. |
| `.github/workflows/trip-buddy-azure.yml` | 301 | OIDC; `ci` (pytest + offline eval dry-run), `eval-gate` (`ENABLE_LIVE_EVAL`), `deploy` (`deploy-backend` / `deploy-all`), `ingest-embeddings`, `stop-postgres`, `teardown`. Never run on GitHub yet. |
| `Practice/app/src/components/AdminOpsPanel.tsx` | 110 | Opt-in Admin Ops (sessionStorage key, Sync Embeddings, error/success). Shown in `SetupPanel.tsx` only when `bot.adminOps?.supportsIngest`. `npm run build` not run (no Node on the Mac). |

Correction (30 Nov 2026, Claude Opus 5.5): the infra and workflow files above **do exist** in `6ea758b`; an earlier note here said they were missing. `AdminOpsPanel.tsx` and its `SetupPanel` wiring were missing from `6ea758b` and were added in the follow-up session (see §10).

### Phase 0 Defect List — ALL RESOLVED (Verified 23 Nov 2026)

1. **[RESOLVED]** `api/core/llminfo.py`: Moved `.removesuffix("/v1/messages")` onto `haiku_endpoint`, added `load_dotenv(override=True)` + `_env()`, and fixed upstream `emded_endpoint` typo to `embed_endpoint`.
2. **[RESOLVED]** `api/bots/trip_buddy/store.py`: Fixed `stay_share` with `// people` (L77) and added the `Travel ({cost.travel_mode})` row inside `interrupt["details"]` (L91–94).
3. **[RESOLVED]** `api/bots/trip_buddy/graph.py`: Added `User preferences: {user_prefs}` to `planner` prompt (L122) and replaced nested double quotes with single quotes (L120, L124).
4. **[RESOLVED]** `api/bots/trip_buddy/rag.py`: Removed unused `os` & `httpx`, cleaned `.cosine_distance`, added `ingest_pending_tips()` batch indexer (`itertools.batched` + `with_for_update(skip_locked=True)`) + `__main__` CLI.
5. **[RESOLVED]** `api/bots/trip_buddy/router.py`: Removed unused `uuid`, fixed `_stream_graph` spelling, and added `POST /admin/ingest` (`require_admin`).
6. **[RESOLVED]** `api/core/users.py`: Changed to `load_dotenv(override=True)` and added `require_admin` (`X-Admin-Key`).
7. **[RESOLVED]** `Practice/requirements.txt`: Switched to `uvicorn[standard]` + `psycopg[binary]` and added `langgraph-checkpoint-postgres` + `psycopg-pool` (kept `httpx` intentionally for Phase 3 Open-Meteo / Phase 5 A2A REST calls).

#### C. Senior-Review Findings (added 21 Nov 2026; these go beyond Phase 0)
Status key:
- **✔ verified:** Claude Opus re-read the line and confirmed it.
- **◐ static:** found by a reviewer reading the code; plausible but not yet confirmed.

Each item names the phase where it should be fixed. Teach these as *interview stories*: the bug, its failure scenario, the fix, and the tradeoff.

| # | Severity | Where | Defect and failure scenario | Fix in |
|---|---|---|---|---|
| C1 ✔ | **Critical** | `router.py:29-33, 108-117` | **`thread_id` is not bound to the user.** User B sends `/resume` with A's `thread_id`, approves **A's** pending booking, and the booking is written under **B's** `user_id`. `ResumeRequest.interrupt_id` is accepted but never checked against the pending interrupt. | P0 (small fix: store an owner per thread and check it; check that `interrupt_id` equals the pending interrupt's `value["id"]` from `trip_graph.get_state(config).tasks[*].interrupts`). Hardened in P2. |
| C2 ✔ | High (by design for the demo) | `users.py:54-70`, `main.py:13-15` | The `X-User-Id` header lets anyone act as any user, and `/api/users` publishes every UUID. This is fine for the demo dropdown. The learner must be able to explain the production path (Entra ID / JWT, then a `sub` claim mapped to `user_id`). | Explain now. Implement in P6c (Easy Auth / Entra). |
| C3 ✔ | High | `graph.py`, `store.py`, `booking_agent/main.py` | **Booking idempotency (R4):** code updated with `UNIQUE(user_id, payload_hash)` (`ux_bookings_user_payload` in `Booking.__table_args__`) + atomic `save_booking_idempotent` (`INSERT ... ON CONFLICT DO NOTHING`), best-effort memory write after booking. *(Code done, unverified against live Postgres until `psql` DDL + integration test run.)* | Done in code (R4); needs live `psql` DDL + integration test |
| C4 ✔ | High | `store.py:50-66`, `graph.py:106` | **Wrong defaults are booked silently.** `nights=2` and `people=2` are never taken from the message, so "3-day trip for 4" books 2 people for 2 nights. An unknown place falls back to `"GOA"`. Substring matching means `"GOA" in "GOAL"`, and the `select` is unordered, so matches are nondeterministic. A `None` `stay` or `cost` raises an `AttributeError`. | P3a: structured extraction (Pydantic `TripRequest(place_id, nights, people, budget)` via `with_structured_output`). Ask a follow-up question when the place is unknown instead of defaulting to Goa. Use word-boundary matching. |
| C5 ✔ | Medium | `rag.py:101-103` | **The RRF place boost swamps the fusion.** `+0.02` is larger than a rank-1 RRF term (1/61 ≈ 0.0164). A same-place tip ranked 1st in one list (0.0364) beats a tip ranked 1st in **both** lists (0.0328). | P1: filter by `place_id` in SQL (or add a small boost of about 0.005), then measure the effect with the eval set. A good "explain your scoring" interview point. |
| C6 ◐ | Medium | `rag.py:121-126` | **Filtered HNSW recall.** `WHERE user_id = …` with `ORDER BY embedding <=> q` lets HNSW scan only about `ef_search=40` candidates **before** the filter, so a user with memories can get 0 rows back. | P1: `SET hnsw.iterative_scan = relaxed_order` (pgvector 0.8+), or use an exact scan for this small per-user table. Explain the tradeoff. |
| C7 ✔ | Medium | `router.py:34-40, 76, 85-92` | **Fake streaming and error leakage.** The full reply is waited for, then split into words with `sleep(0.03)`, plus `sleep(0.25)` per node, so there is no real gain in time to first token. `str(e)` is sent to the client and can expose config or upstream details. Nothing is logged. | P3b: real token streaming. Now: log `exc_info` server-side and send a generic message with a request ID. |
| C8 ✔ | Medium | `llminfo.py:36-43` | There is no `timeout` or `max_retries` on `ChatAnthropic` (the SDK default is long). A new client is built per call. `max_tokens=250` with no `stop_reason` check truncates silently. `str(.content)` breaks once content blocks appear (tools or thinking). | P3a: `get_llm()` cached factory with `timeout=30` and `max_retries=2`. Use `.text` or a content-block join. Log usage (tokens). |
| C9 ✔ | Medium | `graph.py:147, 122`; `graph.py:89-95` | **Stale state.** `feedback` is set on reject, never cleared, and re-injected into later turns in the same thread. On `skip`, client `values` are still saved with `source="default"`. Free-text `avoid` reaches prompts unvalidated, which is a stored prompt-injection surface. | P0/P3: reset `feedback` and `cheaper` in `load_memory`. On skip, ignore `values`. Length-limit and validate prefs. |
| C10 ✔ | Medium | `graph.py:170-173`, `rag.py:74`, `router.py:27-29` | **Unbounded cost.** There is no cap on reject→re-plan loops (each costs an embedding and an LLM call). `index_unembedded_trips()` scans on **every** search, inside a session held open across the embedding HTTP call (`rag.py:53-66`). There is no max length on `ChatRequest.message`. | P1: run indexing at startup or in a script, not per query. P3a: `recursion_limit`, max 3 re-plans, `Field(max_length=2000)`. |
| C11 ✔ | Medium | `graph.py:117-124` | The raw user message is interpolated into the prompt. Required `[doc_id]` citations are **never validated** against the retrieved IDs, so hallucinated citations pass. | P3c: system/user message split, citation validator (cited ⊆ retrieved), poisoned-tip test. |
| C12 ✔ | Gap | whole `Practice/` | **Zero tests, no CI, no migrations** (hand-run SQL plus ad-hoc `ALTER TABLE`), no structured logging, and LangSmith is in `.env` but not verified in code. | §6.0 quality track, starting in P0. |

#### §4C status (30 Nov 2026, static read of live code; nothing below was run)

| # | Status | Evidence / what is still open |
|---|---|---|
| C1 | Closed in code | `router.py` `_check_thread_owner` on `/chat` and `/resume`; `interrupt_id` checked against pending interrupts (409). Owner map is **per process**: lost on restart, not shared across replicas. Live cross-user test not run. |
| C2 | Open (by design) | Still `X-User-Id`. Phase 6c: Easy Auth / Entra ID, `sub` → `user_id`. |
| C3 | Partly closed | Hash verified (`hmac.compare_digest`), A2A sends `Idempotency-Key`, booking agent replays an existing row. No `UNIQUE(payload_hash)` and the replay is select-then-insert, so two concurrent Approves can still double-book. Needs a unique index + `ON CONFLICT`. |
| C4 | Mostly closed | `TripRequest` structured extraction (`graph.py`), word-boundary matching (`tools._matches_word`). `store.py` still falls back to `"GOA"` for an unknown place. |
| C5 | Open | `rag.py` `+0.02` place boost unchanged. |
| C7 | Closed in code | Real `stream_mode=["messages","updates"]`; no fake `sleep`; generic error to client. Time-to-first-token not measured. |
| C8 | Mostly closed | `get_llm` is `lru_cache`d with `timeout=30`, `max_retries=2`; `extract_text` handles content blocks (tested). No `stop_reason`/usage logging yet. |
| C9 | Closed in code | `cheaper`/`feedback` reset in `load_memory`. Not run live. |
| C10 | Closed in code | `MAX_REPLANS = 3`, `recursion_limit: 20`, `message max_length=2000`; indexing moved to `/admin/ingest`. |
| C11 | Closed in code | System/user split, `_sanitize_citations` (tested), injection case in `eval_generation.py`. Eval not run. |
| C12 | Mostly closed | 9 pytest tests + GitHub Actions CI exist (not run in this session). Still no migrations tool (schema changes are hand-run SQL). |

---

## 5. Immutable Frontend <-> Backend Contract (`Practice/app/`)

Do **not** change these wire shapes when modifying backend code (`Practice/api/README.md`, `Practice/app/src/api/types.ts`, `httpClient.ts`):

- **`GET /api/health`** -> `{"status": "ok"}`
- **`GET /api/users`** -> `[{"user_id": "<uuid>", "display_name": "..."}]`
- **`POST /api/bots/trip-buddy/chat`** — Header `X-User-Id: <uuid>`, Body `{"thread_id": "...", "message": "..."}` -> SSE stream
- **`POST /api/bots/trip-buddy/resume`** — Header `X-User-Id: <uuid>`, Body `{"thread_id": "...", "interrupt_id": "...", "resume": <ResumeValue>}` -> SSE stream
- **SSE Frame Format:** `data: <single-line JSON>\n\n` with headers `Cache-Control: no-cache`, `X-Accel-Buffering: no`.
- **ChatEvent Types (`data:` JSON):**
  - `{"type": "token", "text": "..."}`
  - `{"type": "tool", "name": "...", "status": "start" | "end", "detail": "..."}` *(Critical: `"end"` `name` MUST exactly equal `"start"` `name`!)*
  - `{"type": "interrupt", "interrupt": <ApprovalInterrupt | InputInterrupt>}`
  - `{"type": "error", "message": "..."}`
  - `{"type": "done"}` *(Critical: every stream MUST terminate with `done` or `error`, or the React composer stays locked!)*
- **`ResumeValue` Shapes:**
  - `{"action": "approve"}`
  - `{"action": "reject", "feedback": "..."}`
  - `{"action": "submit", "values": {"food": "...", "pace": "...", "avoid": "..."}}`
  - `{"action": "skip"}`

---

## 6. Deep Technical Implementation Roadmap (Phases 0 through 6)

### 6.0 Cross-Cutting Quality Track (runs through EVERY phase, added 21 Nov 2026)
The phases below build features. This track makes them **interview-grade**: it adds the "how do you know it works, what breaks, what does it cost" layer that senior GenAI interviews probe. The capstones the learner does next require this layer too (P7 Vendor Risk, P21 AI Tutor, P22 ClaimSense on the capstone site: gold sets, scorecards, guardrails, structured outputs, offline pytest suites, design notes, IaC). Build the habits here, cheaply, once.

| Track | Start in | Concrete deliverable |
|---|---|---|
| **Tests** | P0 | `Practice/api/tests/` with `pytest`. Use a fake LLM (`langchain_core.language_models.fake_chat_models.GenericFakeChatModel` or a monkeypatched `enquire_llm`) and fake embeddings (`langchain_core.embeddings.DeterministicFakeEmbedding(size=768)`). First tests: `route_after_approval`, the cost maths in `build_plan_from_db` (people split), the C1 thread-ownership check, and `X-User-Id` missing/invalid/unknown → 401 (FastAPI `TestClient`). Grows every phase. |
| **Evals** | P1 | Retrieval: Recall@3 and MRR (vector vs keyword vs RRF). Generation: a golden set of 15–20 queries plus LLM-as-judge for **faithfulness** and **citation validity**. Results go in `docs/metrics.md`. Re-run the evals after every prompt or retrieval change (a regression gate in CI from P6b). |
| **Structured output** | P3a | Pydantic models for `TripRequest` (extraction), `PlanCard` (approval payload), and the LLM recommendation. Use `with_structured_output`. Money is always computed in plain Python, never by the LLM. |
| **Guardrails and security** | P0 (C1, C9) → P3c | Thread ownership, input length limits, prompts split into system and user messages, retrieved and tool text treated as **data**, a citation validator, a poisoned-tip test, and Azure AI Content Safety / Prompt Shields (evaluate whether it is worth the cost). |
| **Reliability** | P2 → P5 | Idempotent booking (C3), timeouts and retries (C8), a cap on re-plans (C10), graceful provider failure, and restart-mid-approval resume. |
| **Observability** | P0 → P6c | LangSmith spans confirmed in P0. Structured logging with a request ID (P3). Log tokens and latency per node. OpenTelemetry → App Insights in P6c. |
| **Cost and latency** | P3 → P6 | Log tokens and ₹ per plan. Measure time to first token and p95 latency. Consider model routing (a cheap model for extraction, a stronger one for synthesis), caching query embeddings, and budget alerts. |
| **Interview kit** | ongoing | See §6.7: ADRs, an architecture diagram, a metrics table, a failure-mode table, and a demo script. |

### Phase 0 (START HERE): Fix the 3 Bugs + First Live End-to-End Smoke Test
- **Status (23 Nov 2026):** **ALL CODE FIXES COMPLETE** (committed in `c6757fb`). Live API/UI/Azure smoke testing is deferred to the final test stage by learner preference.
- **Quality-track items still open (checked in code 23 Nov 2026, after `b2038ff`):** these were not part of the Phase 0 bug list, so they are not done yet. Fold them into the next sub-stage that touches the same file:
  - **C1** (`router.py`): `thread_id` is still not tied to the user, and `interrupt_id` is accepted but never checked.
  - **C9** (`graph.py`): `feedback`/`cheaper` are not reset per turn, so stale feedback leaks into later turns.
  - **C7, second half** (`router.py`): `str(e)` is still sent to the client. Log server-side and send a generic message.
  - **Tests:** `api/tests/` does not exist yet. Add the first 4 offline tests from §6.0 (and `pytest` in `requirements.txt`).
  - **ADR-001** ("Postgres + pgvector + FTS hybrid instead of a dedicated vector DB") is not written yet.
- **Goal:** Prove the full stack (React -> FastAPI -> Postgres/pgvector -> Azure OpenAI Embeddings -> Hybrid RRF -> Azure Claude Haiku -> LangGraph `interrupt()` -> Postgres `bookings` & `user_memories` -> LangSmith trace) works end-to-end.
- **Steps (when running live verification):**
  1. ~~Tutor the learner through applying Must-Fix #1 (`llminfo.py`), #2 (`store.py`), #3 (`graph.py`), and Cleanup #4–7 (`rag.py`, `router.py`, `users.py`, `requirements.txt`).~~ **Done & verified (`py_compile` + offline FastAPI/eval import passed).**
  2. ~~Run `py_compile` + graph import check.~~ **Done.**
  3. Start `uvicorn main:app --reload --port 8000` (from `Practice/api`) and `npm run dev` (from `Practice/app`), open `http://localhost:5173`.
  4. Execute all **5 live test scenarios**:
     - **Test 1 (RAG Backfill + RRF + LLM Citations):** Select `Asha`, ask `"Plan a 3-day budget trip to Goa in July"`. Confirm tool lines (`node:load_memory`, `node:onboarding`, `node:planner`), Azure embeds all 19 `travel_tips` rows, and Claude Haiku cites `[goa-season]` / `[goa-areas]` inline while respecting Asha's preferences.
     - **Test 2 (Conditional Loop / Re-plan):** On the Approval card, click **Request changes** and enter `"find something cheaper"`. Confirm `route_after_approval` loops back to `planner` with `cheaper=True`, selects `Palm Grove Homestay` (₹1,800/night), and displays corrected `stay_share = 1800` + Travel row.
     - **Test 3 (Approve -> DB Booking + Episodic Memory):** Click **Approve**. Confirm `book_trip` runs, inserts 1 row into `bookings`, and inserts 1 embedded memory into `user_memories` for Asha.
     - **Test 4 (Cross-User Memory Isolation):** Click **New chat** as `Asha` and ask `"Plan another beach trip"` -> verify Asha's memory is retrieved. Switch dropdown to `Ravi` and ask `"Plan a beach trip"` -> verify Ravi sees **zero** of Asha's memories.
     - **Test 5 (Onboarding Interrupt + Persistence):** Switch to `New user (no preferences)`, send a prompt -> verify `input` interrupt card renders -> submit/skip -> verify `users.prefs` JSONB and `has_prefs = true` persist in Postgres and a **New chat** for that user does NOT ask onboarding again.
  5. Verify DB state in `psql -h 127.0.0.1 -p 5433 -U postgres -d trip_buddy`:
     ```sql
     SELECT count(*) FILTER (WHERE embedding IS NULL) AS unembedded, count(*) AS total FROM travel_tips;
     SELECT booking_id, user_id, place_id, stay_name, total_per_person, status FROM bookings;
     SELECT user_id, content, embedding IS NOT NULL AS has_vec FROM user_memories;
     ```
     Expected: `(0, 19)` in `travel_tips`, `>= 1` confirmed booking, `>= 1` memory for Asha's `user_id` only.
  6. **Azure AI Foundry Diagnostics (if HTTP errors occur during Test 1):**
     - If `ChatAnthropic` returns `401`/`403` on Azure AI Foundry `/anthropic`: add `default_headers={"api-key": api_key}` to `ChatAnthropic(...)` in `core/llminfo.py` (some Foundry gateways require `api-key` rather than `x-api-key`).
     - If `AzureOpenAIEmbeddings` returns `400` on `dimensions`: confirm `api_version` is `"2024-10-21"`.
  7. **LangSmith Verification:** Confirm runs appear under `LANGSMITH_PROJECT` with `AzureOpenAIEmbeddings` and `ChatAnthropic` child spans.
  8. **Git Checkpoint:** ~~Commit all Milestone 1–3b/3c files cleanly.~~ **Done in `c6757fb` (`.env` excluded).**

### Phase 1: Expand RAG Corpus (50–80 Docs) + Seeded Memories + Retrieval Evaluation (`Recall@k`)
- **Status (23 Nov 2026):** **ALL CODE COMPLETE** (`ingest_pending_tips` in `rag.py`, `POST /admin/ingest` in `router.py`, `require_admin` in `core/users.py`, and 18-case benchmark in `eval_rag.py`). Remaining for Phase 1 (can be run in Phase 1 chat or final test stage): paste 79 additional tips into `psql -d trip_buddy`, run `ingest_pending_tips`, and run `eval_rag.py`.
- **Design Doc Target:** Section 3 (`50–80 quality travel docs`, `2–3 seeded dummy users with memories`, `small test set, recall@k`).
- **Implementation:**
  1. Run the `INSERT INTO travel_tips ...` SQL **directly in `psql`** (`-d trip_buddy`) to expand `travel_tips` from 19 to **50–80 distinct, high-signal travel docs** (`ON CONFLICT (doc_id) DO NOTHING`, `embedding` left `NULL` so `ingest_pending_tips()` embeds only new rows via Azure)—do **not** store seed `.sql` or hardcoded data files in the repo code. Cover: month-by-month weather/monsoon nuances across all 10 places, neighborhood/area tradeoffs (quiet vs party, family vs backpacker), vegetarian/local food guides, transport options (train vs flight vs overnight bus), packing/safety rules, and group-size cost rules.
  2. Seed 2–3 realistic past-trip memories each for `Asha` and `Ravi` directly via `AsyncPostgresStore` (once Phase 2 Store is wired, using a one-off CLI command—not committed seed data in app code—e.g., Asha prefers quiet South Goa / vegetarian cafés / dislikes long winding drives; Ravi prefers budget hostels / trekking / adventure rafting).
  3. Create `api/bots/trip_buddy/eval_rag.py` (**Done**) with **15–20 labeled test queries** (`query`, `place_id`, `expected_doc_ids`) that benchmarks **Vector-only (`pgvector`) vs Keyword-only (`ts_rank`) vs Hybrid RRF** using **`Recall@3`** and **`MRR`**, plus an automated **cross-user isolation assertion** verifying Asha's query never leaks Ravi's memories (and vice versa).
- **Acceptance:** `Recall@3` and `MRR` printed cleanly; RRF >= single-mode baselines; isolation assertion passes 100%.
- **Quality-track additions (21 Nov):**
  - Fix **C5**: re-measure after changing the place boost.
  - Fix **C6**: `hnsw.iterative_scan`, or an exact scan, plus a test where a user with memories must get ≥ 1 back.
  - Move `index_unembedded_tips()` out of the query path (C10).
  - Add **generation evals**: LLM-as-judge faithfulness on about 10 answers, plus a check that cited `[doc_id]`s ⊆ retrieved IDs.
  - Sweep `ef_search` (40/100/200), recording recall vs latency.
  - Record everything in `docs/metrics.md`.
  - Write **ADR-002** ("Hybrid RRF, k=60, and why not raw score blending").

### Phase 2: Stateless Persistence (`AsyncPostgresSaver` + `AsyncPostgresStore`) + Payload Hash Binding (`payload_hash`)
- **Status (23 Nov 2026):** **ALL CODE COMPLETE, VERIFIED & COMMITTED in `e69d5d4`.** (Deferred DB step for live testing stage: run `ALTER TABLE bookings ADD COLUMN IF NOT EXISTS payload_hash TEXT;` in `psql -d trip_buddy` and ensure `pip install langgraph-checkpoint-postgres psycopg-pool` is installed in `.venv`.)
- **Architectural Why:** `InMemorySaver()` stores graph checkpoints in process RAM. On Azure Container Apps (scale-to-zero or multiple instances), clicking **Approve** hits a fresh container and loses the paused thread. State and user memory must live in PostgreSQL.
- **Packages (`Practice\.venv` & `Practice/requirements.txt`):** `langgraph-checkpoint-postgres`, `psycopg-pool` (listed in `requirements.txt`; install into `Practice\.venv` if not yet installed).
- **Key Implementation Details & Traps (Completed in `e69d5d4`):**
  1. Refactored `api/bots/trip_buddy/graph.py` to export `build_trip_graph(checkpointer, store)` (with `InMemorySaver()` / `InMemoryStore()` fallbacks). Converted all 5 nodes to `async def`, injected `*, store: BaseStore`, offloaded sync SQLAlchemy/LLM calls with `await asyncio.to_thread(...)`, and migrated preferences to `("prefs", user_id)` (`"profile"`, `index=False`) and episodic memories to `("memories", user_id)` (`{"text": ...}`) inside LangGraph's native **`AsyncPostgresStore`**.
  2. Added FastAPI `lifespan` in `api/main.py`:
     - **CRITICAL WINDOWS TRAP:** `psycopg` v3 async fails on Windows' default `ProactorEventLoop`. At the top of `api/main.py`, set `if sys.platform == "win32": asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())` and run `uvicorn main:app --loop asyncio --reload --port 8000`.
     - Converted `DATABASE_URL` from `postgresql+psycopg://` to `postgresql://` for `psycopg_pool.AsyncConnectionPool`.
     - **CRITICAL TRAP:** `AsyncConnectionPool` passes `kwargs={"autocommit": True, "prepare_threshold": 0}` (without `autocommit=True`, `await checkpointer.setup()` fails on `CREATE INDEX CONCURRENTLY`; without `prepare_threshold=0`, pooled connections fail on prepared statement collisions).
     - Shared one `AsyncConnectionPool` between **`AsyncPostgresSaver(pool)`** and **`AsyncPostgresStore(pool, index={"dims": 768, "embed": get_embeddings(768), "fields": ["text"]})`**, called `await checkpointer.setup()` and `await store.setup()` once at startup, compiled `app.state.trip_graph = build_trip_graph(checkpointer, store)`, and exposed it cleanly in `router.py` via `getattr(request.app.state, "trip_graph", trip_graph)`.
  3. **CRITICAL LANGGRAPH `interrupt()` TRAP:** Verified NO side-effecting DB write (`store.aput`, `save_booking`) ever executes *before* `interrupt(...)` inside any node.
  4. **Cryptographic Payload Binding:**
     - `ALTER TABLE bookings ADD COLUMN IF NOT EXISTS payload_hash TEXT;` (run in `psql -d trip_buddy` before live DB test).
     - In `store.py`, computed canonical SHA-256 `payload_hash` (`computer_payload_hash`), embedded it in `interrupt["payload"]["payload_hash"]`, and verified it in `save_booking` via `hmac.compare_digest` before saving `bookings.payload_hash`.
- **Adversarial Verification (during final live E2E test stage):** Start chat -> pause at Approval card -> **`Ctrl+C` and restart `uvicorn`** -> click **Approve** in React -> booking succeeds from Postgres checkpoint tables and `bookings.payload_hash` matches the approved payload!
- **Quality-track items still open (checked 23 Nov 2026):** `payload_hash` is now computed and checked with `hmac.compare_digest` (done). Still open from **C3**:
  - No `UNIQUE(payload_hash)` + `ON CONFLICT DO NOTHING`, so a double-click on Approve or a retry after a failed memory write can still create 2 bookings.
  - Make the memory write best-effort, after the booking. Add an approval state machine (`pending → approved → booked`).
  - Adversarial tests: double-click Approve gives exactly 1 booking; a memory/embedding failure still gives exactly 1 booking; user B resuming A's thread is rejected (C1).
  - Consider **Alembic** for the `payload_hash` migration instead of an ad-hoc `ALTER TABLE` (a common interview question).
  - Write **ADR-003** ("`interrupt()` HITL + Postgres checkpointer; why side effects go after interrupts").

### Phase 3 (RESUME HERE NEXT): Live Weather Tool (Open-Meteo) + True Tool-Calling Agent Loop (`bind_tools`) + Real Token Streaming
- **Status (23 Nov 2026):** **Phase 3 Warm-Up Concept Questions COMPLETE. Ready to implement Sub-Stage 3A (`core/llminfo.py` + `bots/trip_buddy/tools.py`), then Sub-Stage 3B (`bots/trip_buddy/graph.py` + `bots/trip_buddy/router.py`).**
- **Architectural Why:** Currently `planner` unconditionally queries one stay and passes a static prompt to `enquire_llm`. Real agentic planning lets the LLM choose tools (`get_weather`, `search_stays`, `compute_trip_cost`, `search_travel_tips_tool`), preserves earlier tool results across reject/re-plan cycles, and streams real LLM tokens instead of artificial `asyncio.sleep(0.03)` word-splitting.
- **Dissected into 2 Connected Sub-Stages (per `AGENTS.md` teaching rules):**
  - **Sub-Stage 3A (`core/llminfo.py` + `bots/trip_buddy/tools.py`):**
    1. Refactor `core/llminfo.py` to expose `get_llm(max_tokens: int = 500) -> ChatAnthropic` (plus `get_chat_model = get_llm` alias for the 3-bot platform, and reuse `get_llm(250)` inside `enquire_llm`).
    2. Create `api/bots/trip_buddy/tools.py` with 5 LangChain `@tool` functions + `TOOLS = [...]`:
       - `get_weather(place_id: str, days: int = 3)` calling Open-Meteo (`https://api.open-meteo.com/v1/forecast`, free, no API key, `PLACE_COORDS` lat/lon dictionary for all 10 places; docstring notes forecasts cover ~14 days, so trips beyond 2 weeks fall back to `search_travel_tips_tool`).
       - `lookup_destination(place: str)`
       - `search_stays(place_id: str, max_price: int | None = None)`
       - `compute_trip_cost(travel_cost_per_person, room_price_per_night, daily_spend_per_person, people=2, nights=2)`
       - `search_travel_tips_tool(query: str, place_id: str | None = None)`
  - **Sub-Stage 3B (`bots/trip_buddy/graph.py` + `bots/trip_buddy/router.py`):**
    3. Upgrade `graph.py` `planner` to a ReAct tool loop (`get_llm().bind_tools(TOOLS)` + `ToolNode(TOOLS)` / conditional tool edge, producing structured plan details + `interrupt()` approval card with `payload_hash`). On `reject`, `MessagesState` / message list retains prior `weather` and `tips` tool outputs so the LLM only re-calls `search_stays` / `compute_trip_cost` when user asks for cheaper stays.
    4. Upgrade `router.py` to `astream(..., stream_mode=["messages", "updates"])`: emit `token` SSE events directly from `AIMessageChunk` text deltas (no fake sleep) and emit matching `tool` `start`/`end` events for tool calls (`ToolMessage` / `tool_calls`).
- **Quality-track additions (from the 21 Nov senior review, mapped onto the two sub-stages):**
  - **3A:**
    - A Pydantic `TripRequest(place_id, nights, people, budget)` extraction via `with_structured_output`, fixing **C4** (no silent `nights=2`/`people=2`/`"GOA"` defaults; ask a follow-up question when the place is unknown).
    - `get_llm()` with `timeout` and `max_retries` (**C8**).
    - Open-Meteo calls with a timeout and graceful fallback.
    - The cost tool stays pure Python.
    - Tests: a fake LLM with scripted `tool_calls` picks the right tool, and the cost maths is checked.
  - **3B:**
    - Real token streaming (**C7**). Measure **time to first token** before and after, and record it in `docs/metrics.md`.
    - Handle client disconnects.
    - `recursion_limit`, max 3 re-plans, and a message length limit (**C10**).
    - Guardrails (**C11**): system/user prompt split, a citation validator (cited ⊆ retrieved), RAG and tool text treated as data, and a **poisoned travel tip** test.
    - Write **ADR-004** ("Tool-calling loop vs a fixed pipeline; where the LLM is and isn't trusted").

### Phase 4: MCP Server (`mcp-tools`)
- **Reference:** `excersices/Lab-project/Notes/Trip-Buddy/trip_mcp_server.py`.
- **Justified Because:** Both the **Trip Planner** and **Booking Agent** (Phase 5) share the exact same database lookup and cost/weather tools.
- **Implementation:**
  - Create `api/mcp_tools/server.py` using `FastMCP` backed by PostgreSQL (NOT in-memory SQLite!) exposing `lookup_destination`, `search_stays`, `compute_trip_cost`, `get_weather`, `search_travel_tips`, plus resources (`trips://destinations`, `trips://place/{place_id}`).
  - Install `langchain-mcp-adapters` and connect `graph.py` via `MultiServerMCPClient` (stdio locally; streamable-HTTP/SSE when containerized).
- **Quality-track additions (21 Nov):**
  - A tool allow-list and auth on the HTTP transport.
  - `user_id` is never an MCP tool argument chosen by the LLM.
  - Contract tests for each MCP tool.
  - Interview talking point: "MCP vs plain `@tool` functions: when is the extra process worth it?"

### Phase 5: Separate Booking Agent Over A2A
- **Reference:** `excersices/Lab-project/Notes/Trip-Buddy/trip_14_a2a_client_demo.py` & `trip_15_a2a_agent.py`.
- **Implementation:**
  - Build standalone FastAPI service `api/booking_agent/main.py` (port `8001` locally, separate Container App on Azure) serving `GET /.well-known/agent.json` (Agent Card) and task endpoint (`POST /tasks/send` or JSON-RPC) that validates `payload_hash`, verifies `stay_id` & price against Postgres/MCP, inserts into `bookings`, and returns the confirmation code.
  - Update `book_trip` node in `graph.py` to invoke `BOOKING_AGENT_URL` over A2A (via `httpx.AsyncClient` — external HTTP service call, NOT an LLM call).
- **Scope note (21 Nov):** Keep this phase **small**. The capstones (Project B Supervisor Agent, P11 Teams of Agents) go deeper on multi-agent work.
- **Must-haves:**
  - Timeout, retry, and an idempotency key carried across the service boundary (the same `payload_hash`).
  - The service authenticates the caller (a shared secret now, Managed Identity in P6c).
  - Write **ADR-005** ("A2A separate agent vs a supervisor/sub-agent graph vs a plain internal API: the tradeoffs").

### Phase 6: Containerization & Azure Deployment
- **References:** `AZURE_REPLACEMENTS.md`, `TRIP_BUDDY_HANDOFF.md`, `Practice/app/Dockerfile`, `Practice/app/nginx/default.conf.template`.
- **Implementation:**
  1. Create `api/Dockerfile` (Python 3.12+ slim, installs `requirements.txt`, runs `uvicorn main:app --host 0.0.0.0 --port 8000`) and `Practice/docker-compose.yml` (`pgvector/pgvector:pg17`, `api`, `web`, `mcp-tools`, `booking-agent`) for local container verification on personal PC.
  2. Azure Deployment:
     - **Set a Budget Alert FIRST** in Azure Cost Management (trial $200/30-day credits; confirm B1ms PostgreSQL SKU and free-service eligibility in account).
     - **Azure Database for PostgreSQL Flexible Server:** allow-list `vector` in `azure.extensions`, connect with `?sslmode=require`.
     - **Azure Container Apps (Consumption, scale-to-zero):** `web` (external ingress, `API_UPSTREAM` pointing to internal `api`), `api` (internal ingress), plus `mcp-tools` and `booking-agent` (internal). Note: images can be built remotely with `az acr build` even without local Docker.
     - Store secrets in Azure Key Vault / Container Apps Secrets; prefer Managed Identity where supported.
- **Split (21 Nov): teach this phase as three sub-phases.** Do the full Azure deployment **once, here**. ClaimSense (P22) and the other capstones reuse the same IaC pattern.
  - **6a, Containers:**
    - A slim **non-root** image with a `HEALTHCHECK`, and `docker compose up` working on the personal PC.
    - Pin the Python version (3.12+; the f-string quote fix from Defect #3 matters here).
  - **6b, IaC + CI/CD:**
    - **Bicep** (or `azd`) for Container Apps, PostgreSQL Flexible Server, Key Vault, and Log Analytics.
    - GitHub Actions: `pytest` → eval regression gate (§6.0) → `az acr build` → deploy. Use OIDC federated credentials, not stored secrets.
    - One-command teardown.
  - **6c, Identity + observability + cost:**
    - **Managed Identity** with Entra auth to PostgreSQL and Azure OpenAI (no API keys in the container).
    - Easy Auth / Entra sign-in replacing the `X-User-Id` header (**C2**).
    - OpenTelemetry → App Insights dashboards (per-node latency, tokens, errors).
    - A budget alert, and a small `locust` run recording p95 latency under N concurrent SSE users.
    - Write **ADR-006** ("Container Apps + Postgres Flexible Server instead of AKS / AI Search").

### 6.7 Interview Kit (build it as you go; this is what you actually present)
Location: `Practice/docs/`.
- `docs/adr/ADR-00N-*.md`: one per decision named in the phases above. Format, 3–6 lines each: Context → Decision → Alternatives rejected → Consequences.
- `docs/architecture.md`: one diagram (Mermaid is fine) showing the React → nginx → FastAPI → LangGraph → Postgres/pgvector → Azure OpenAI / Haiku flow, **with trust boundaries marked** (where `user_id` enters, where LLM output is trusted or not).
- `docs/metrics.md`: a table that is **filled in with real numbers**: Recall@3, MRR, faithfulness %, citation validity %, time to first token, p95 latency, tokens and ₹ per plan, booking idempotency pass rate, and the cross-user isolation pass rate.
- `docs/failure-modes.md`: one row per failure (restart mid-approval, double approve, cross-user resume, provider timeout, poisoned document, embedding outage), each with its behaviour and the test that proves it.
- `docs/demo-script.md`: a 90-second demo plus the "tell me about a hard bug" story (good candidates: C1 thread hijack, C3 duplicate booking, C5 RRF boost maths).
- **Interview drill:** at the end of each phase, the tutor asks 4 senior questions grounded in the code just written (Prompt 4) and critiques the answers bluntly.

**Capstone map** (from https://balajiraghuram92.github.io/AWS-Capstone/, read 21 Nov 2026). These are the skills each Trip Buddy phase rehearses:
| Trip Buddy phase | Rehearses for |
|---|---|
| P1 hybrid RAG + evals | P4 Production RAG, P7 Vendor Risk (policy RAG, gold set), P21 AI Tutor (Chroma+BM25+RRF, hit@k) |
| P2 checkpointer + HITL + idempotency | P22 ClaimSense (`interrupt()`, human gate, audit trail), P7 human approval gate |
| P3 tools, structured output, guardrails | P23 Mini Cursor (tool loop, approvals, injection guards), P22 structured extraction, P6 prompt-injection resistance |
| P4 MCP | P20 Nova + Brown (agents as MCP servers), P7 optional MCP |
| P5 multi-agent | P11 Teams of Agents, Project B Supervisor |
| P6 IaC + CI/CD + observability | P22 M6 (IaC deploy + teardown), P18 GitHub Actions OIDC, P7/P13 tracing and release gates |

---

## 7. Ready-to-Use Prompt Playbook (Model-Agnostic: Claude Opus, Gemini, GPT)

Copy and paste the prompt that matches what you are doing into the new session (any model):

### Prompt 1 — Fresh Session Kickoff (Use to Start Phase 0)
> Read `AGENTS.md`, `excersices/Lab-project/Practice/TRIP_BUDDY_PLANNER_HANDOFF.md` (all of it, especially §1, §4, §6.0, and the latest **§10 Session Log** entry), and `excersices/Lab-project/Practice/api/README.md`. Before doing anything else, tell me: which machine you think I'm on, which defects in §4 are still open, and what the §10 log says is next.
>
> Strictly follow Section 1 of `TRIP_BUDDY_PLANNER_HANDOFF.md`, including the Senior Quality Bar (guardrail 6) and the Session-End Handoff Protocol (guardrail 7):
> - You are my senior tutor and adversarial code reviewer. **Do NOT edit any `.py` files directly** unless I explicitly ask.
> - For every fix or new file, give: (A) concise engineering rationale, (B) pseudocode + terminologies, (C) a `<details>` collapsible reference code card, and (D) exact verification checks.
> - First, re-read the live files mentioned in **Phase 0** (`api/core/llminfo.py`, `api/bots/trip_buddy/store.py`, `api/bots/trip_buddy/graph.py`, `api/bots/trip_buddy/rag.py`, `api/bots/trip_buddy/router.py`, `api/core/users.py`) to confirm exact current line numbers, summarize any diffs from the handoff doc, and guide me through fixing the Phase 0 bugs and running our first live end-to-end smoke test.

### Prompt 2 — Deep 6-Axis Code Audit (Use After Writing or Editing Python Files)
> Audit my changes across `[list files you touched]`.
>
> Re-read each file completely, run `py_compile` and safe import checks using `excersices\Lab-project\Practice\.venv\Scripts\python.exe`, and inspect every line against the **6-Axis Review Protocol** in `TRIP_BUDDY_PLANNER_HANDOFF.md` Section 1:
> 1. Syntax, URL construction, f-string/type correctness
> 2. Async/SSE safety (no event-loop blocking, matching `tool` start/end names, guaranteed `done`/`error` termination)
> 3. SQLAlchemy 2.0 + PostgreSQL 18.7 + `pgvector` schema/index/session lifecycle
> 4. LangGraph `State`, `interrupt()` re-execution idempotency, checkpointer serialization, conditional edges
> 5. Security & multi-user isolation (`user_id` only from header -> `RunnableConfig`, `WHERE user_id = :uid` before vector ranking, approved payload binding)
> 6. `AGENTS.md` compliance (only LangChain/LangGraph for LLM & embeddings, fail-fast `ValueError`, no silent fallbacks)
> 7. Senior quality bar (§1 guardrail 6): is there an offline test, a measured number, a named failure mode, and an ADR where a tradeoff was made? Are timeouts, retries, token and cost limits, and logging in place?
>
> Output **Must-Fix**, **Should-Fix**, and an explicit **Evidence Ledger** (Ran & Passed / Read Statically / Untested). Update the §4 status of any defect you confirm fixed. Do NOT edit my `.py` files.

### Prompt 3 — Deep Design + One-Script-at-a-Time Teaching (Use When Starting Phases 1–6)
> Let's begin **Phase [N]** from `TRIP_BUDDY_PLANNER_HANDOFF.md` (Section 6).
>
> Before giving code, push your architectural thinking first:
> 1. Re-read the existing files we will touch and `AZURE_REPLACEMENTS.md` if Azure services are involved.
> 2. Identify the top 3 subtle failure modes, concurrency/serialization traps, or interview-level design tradeoffs in Phase [N] and propose our exact design + DB changes to approve first.
> 3. Once we align (or if there's only one clean path, state why briefly and proceed to script 1), teach **one script or SQL migration at a time** using the 4-part format (Why -> Pseudocode + Terminologies -> `<details>` Reference Code Card -> Adversarial Verification Checks).

### Prompt 4 — Live E2E Verification & Senior Azure AI Interview Drill (Use at End of Any Phase)
> Phase [N] edits are done. First, give me an exact live test & verification checklist (negative tests: missing/invalid `X-User-Id` -> 401, cross-user memory isolation between Asha and Ravi, server-restart resume if Phase >= 2, SQL queries to verify persisted rows/vectors, and LangSmith trace checks).
>
> After I report the live test outputs, grill me with **4 tough senior-level Azure AI / Agentic Systems interview questions** directly grounded in the code I just wrote (why RRF over raw scores, why `WHERE user_id` before HNSW `ORDER BY`, why `autocommit=True` / `prepare_threshold=0` on `AsyncPostgresSaver`, why `interrupt()` re-runs nodes, etc.). Wait for my answers and critique them bluntly.

### Prompt 5 — End-of-Session Handoff Refresh (Use Before Closing a Chat or Switching Models)
> Update `excersices/Lab-project/Practice/TRIP_BUDDY_PLANNER_HANDOFF.md`, `CLAUDE.md`, and `excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md` to reflect our verified state right now:
> - Re-read modified `.py` files, run `py_compile`, and check `git status -s` + PostgreSQL table/embedding counts (using `BypassSandbox: true` only for the DB check script).
> - Update completed phases, exact line numbers of any remaining defects, installed packages, and next immediate step.
> - Append a dated entry to **§10 Session Log** (model name, what changed, ran vs read, next step, open questions).
> - **Verify zero `.env` secret values appear in any markdown file.**

---

## 8. Current Git Working Tree Snapshot (as of 30 Nov 2026)

Recent commits (`git log --oneline -10`):
- `6ea758b` Dashboard and Azure work kickoff *(GPT run of prompts 1–3: Bicep, workflow, infra README, admin API client; AdminOpsPanel missing)*
- `24099c9` dashboard-ai-eng-prompts *(`Practice/docs/prompts/01–03`)*
- `216f5b8` phase 6 done
- `a10b183` Phase 6
- `f366f7e` Phase 5 finished
- `3d6454d` Phase 4 - MCP Server Implementation
- `f773040` Merge branch 'capstone-projects-all-22'
- `f1ea14e` Restructure STAGES.md to 2-3 stages per phase, close code gaps in P7, P8, P9, P14, P16, P18, P23
- `fc3f7a6` Build skipped items, record decisions, second audit, audit-gap fixes
- `c377853` Run the offline test suites for all 22 capstones and fix what failed

Working tree (30 Nov 2026): `main` was clean at `6ea758b`; the follow-up session's changes (AdminOpsPanel, infra fixes, docs) are uncommitted until the learner commits them.

> **Commit Discipline:** Always inspect `git status` before committing and verify `.env` is NOT listed.

---

## 9. Related Repository Docs Map

- [`AGENTS.md`](../../../AGENTS.md) — Mandatory coding/architecture rules (LangChain-only for LLM & embeddings, fail-fast `ValueError`, Azure guidance pointer).
- [`CLAUDE.md`](../../../CLAUDE.md) / [`GEMINI.md`](../../../GEMINI.md): model-specific entry points. Both defer to `AGENTS.md` and this file. `CLAUDE.md` also holds the progress tracker (Session 1, Session 2, Trip Buddy).
- Capstone project briefs: https://balajiraghuram92.github.io/AWS-Capstone/ (P1–P23; see the §6.7 capstone map).
- [`AZURE_REPLACEMENTS.md`](../../../AZURE_REPLACEMENTS.md) — AWS-to-Azure mapping & learning priorities (guidance only, not a checklist).
- [`TRIP_BUDDY_HANDOFF.md`](../../../TRIP_BUDDY_HANDOFF.md) — Original Azure cloud hosting & cost planning decisions ($200 trial credit notes, managed Azure Container Apps + Postgres Flexible Server).
- [`TRIP_BUDDY_DESIGN_SUMMARY.md`](./TRIP_BUDDY_DESIGN_SUMMARY.md) — High-level product requirements, data/memory split, request flow, and capstone project map.
- [`api/README.md`](./api/README.md) & [`app/README.md`](./app/README.md) — Frontend <-> backend wire contract and local/Docker run guide.
- [`excersices/Lab-project/Notes/Trip-Buddy/`](../Notes/Trip-Buddy/) — Course reference scripts (reference only, NOT the architecture blueprint).

---

## 10. Session Log (append-only; newest at the bottom; every model MUST add an entry before handing over)

Entry format:
```
### YYYY-MM-DD: <model> on <machine>
- Changed:
- Verified (ran):      | Read only:
- Defects closed (§4 IDs):
- Next step:
- Open questions for learner:
```

### 2026-11-20: previous model session on office machine
- Changed: wrote this handoff. Learner committed Milestones 1–3c code plus docs as `f733245`.
- Verified (ran): `py_compile` on all 9 files, graph import, live DB schema and row counts. | Read only: Defects #1–#7.
- Next step: Phase 0.

### 2026-11-21: Claude Opus 5.5 on second checkout (`C:\Users\balaj\Documents\...`, no venv)
- Changed (docs only, no `.py` edits): added the §4C senior-review findings C1–C12, the §6.0 quality track, quality additions for each phase, the P3 and P6 splits, the §6.7 interview kit and capstone map, guardrails 6–8, made the prompts model-agnostic, and added this log. `AGENTS.md` is now the model-agnostic rulebook. Added `GEMINI.md`. Fixed `.gitignore` for `Practice/.venv` and `__pycache__`.
- Verified (ran): `ast.parse` of all 9 API files under Python 3.13. | Read only: re-confirmed Defects #1–#7 still open, and C1, C3–C5, C7–C12 confirmed by reading the lines. C6 is static only.
- Defects closed: none.
- Next step: **Phase 0.** Ask which machine the learner is on (create the venv if needed), then tutor fixes #1–#3, then C1 and C9, then hygiene #4–#7. Then the first 4 offline tests, the live E2E Tests 1–5, and ADR-001.
- Open questions for learner: which machine the next sessions run on. Whether the learner wants C1 done in Phase 0 (recommended) or deferred.
- Handover: Claude Opus continues until **Mon 23 Nov 2026 morning**, then Gemini takes over. Opus must write the final log entry before then.

### 2026-11-23: Claude Opus 5.5, merge of the 21 Nov docs into `b2038ff`
- Changed (docs only, no `.py` edits): resolved the stash-pop conflicts between the 21 Nov handoff updates and the newer upstream docs (Phase 0–2 done). Kept upstream status, §8 and the 3A/3B sub-stage split. Re-attached the still-open quality items (C1, C3, C7, C9, tests, ADRs) to Phase 0/2/3. `CLAUDE.md`/`GEMINI.md` stay as `@AGENTS.md` imports. Added the start-here, quality bar, invariants and session-end sections to `AGENTS.md`.
- Verified (ran): grep of `router.py`, `graph.py`, `store.py` for C1/C3/C9 status; no `api/tests/` folder. | Read only: the rest.
- Next step: **Phase 3, Sub-Stage 3A** (per upstream), plus the open quality items listed under Phase 0/2/3.
- Handover: Gemini takes over from today.

### 2026-11-26: Claude Haiku 5.5 (Claude Code, with subagents) on macOS, after a reclone
- Changed (no Trip Buddy files touched): built all 22 AWS capstone projects under `excersices/AWS-Capstone-Projects/` (P2–P23; P1 is this Trip Buddy project). Each has `docs/DESIGN.md`, `docs/PHASES.md`, ADRs and `code/` with offline tests. Each project had a separate static review pass, and P7 had a cross-part review. Added progress notes to `AGENTS.md`, and status and open items to the capstone `README.md`.
- Verified (ran): none. | Read only: every capstone file, statically.
- Defects closed (§4 IDs): none. §4 is the Trip Buddy list, and it is unchanged.
- Git snapshot (§8): `main` at `45191b4` already contained the capstone files, and matched `origin/main`. This session committed to `capstone-projects-all-22` and pushed it to `origin`. A secret scan of the capstone files found no key-shaped strings. `.env.example` files hold names and placeholders only.
- Next step: Trip Buddy Phase 3, Sub-Stage 3A, unchanged.
- Later the same session (commit `c8c1fb3`, on `capstone-projects-all-22`): `excersices/.env.txt` was untracked with `git rm --cached` and is now ignored by `.gitignore` (`.env.txt` at any depth). The file stays on disk. It was tracked since `1e20a06` and is still in history on `origin/main`, so any real key in it must be rotated. Purging history needs a force-push; not done.
- Open questions for learner: (1) Rotate the DeepInfra and LangSmith keys if they were real. Decide whether to purge `.env.txt` from history. (2) Sign-off on the P13 gate thresholds and the placeholder prices in P10, P13 and P14. (3) The open items table in `excersices/AWS-Capstone-Projects/README.md`.
- Handover: this session ends here. The next model reads this entry before changing Trip Buddy.

### 2026-11-30: Claude Opus 5.5 (Claude Code desktop) on macOS — completing prompts 01–03 after `6ea758b`
- Context: GPT ran `Practice/docs/prompts/01–03` in `6ea758b`. It added the admin API client, Bicep, workflow and infra README, but **not** `AdminOpsPanel.tsx`, its `SetupPanel` wiring or styles, and it wrote in §4 and `AGENTS.md` that the infra files were missing (they were not).
- Changed: created `app/src/components/AdminOpsPanel.tsx`; wired it into `SetupPanel.tsx` (only when `adminOps.supportsIngest`); added `.admin-ops*` styles and `input[type=password]` styling; `IngestResult` and the mock now use `indexed` (the field `rag.ingest_pending_tips()` really returns, not `embedded`); 403 message matches `require_admin` (it never returns 401). `main.bicep`: chained PG firewall → `azure.extensions` → `require_secure_transport` → database with `dependsOn` (parallel updates fail with `ServerIsBusy`), commented the 0.0.0.0 firewall rule. Workflow: start a stopped Postgres **before** the Step 1 Bicep deploy (Bicep cannot update a stopped server). Infra README: workflow action table, re-grant roles after `teardown`, known limits. Docs: §4 inventory corrected, §4C status table, §8, `AGENTS.md` progress, design summary §11–12.
- Verified (ran): workflow YAML parses (Ruby `YAML.load_file`: 6 jobs); secret scan of changed files (no key-shaped strings); brace balance of `main.bicep` and `AdminOpsPanel.tsx`. The Mac has no Node, `az`, or Python 3.12 venv, so `npm run build`, `az bicep build` and pytest were **not** run. | Read only: all files above, plus static grep of `router.py`, `graph.py`, `store.py`, `llminfo.py`, `booking_agent/main.py`, `rag.py` for §4C.
- Defects closed (§4 IDs): C1, C7, C9, C10, C11 closed in code; C3, C4, C8, C12 partly; C2, C5 open. All static.
- Next step: on a machine with Node + Python 3.12, run `npm run build` (app), `pytest -v api/tests/test_trip_buddy.py`, then local live DB/Azure E2E. Then the first `deploy-backend` run on GitHub Actions and Phase 6c (Easy Auth / Entra ID, Key Vault references, C3 unique index). Then Batch 1 capstone P21.
- Later the same session (dashboard ↔ pipeline integration): added a `web-ci` job (`npm ci && npm run build`) that `deploy` now needs; `deploy-backend` keeps an existing `web` on its current image (new Bicep `webImageTag`), so `api` stays internal and `web`'s `API_UPSTREAM` stays valid; added `Practice/.dockerignore` for the API build context; documented `POST /admin/ingest` in `api/README.md` and the Admin Ops flag and pipeline in `app/README.md`. Traced statically: UI `/api/bots/trip-buddy/admin/ingest` → Vite proxy / nginx `/api/` → `main.py` prefix `/api/bots/{bot_id}` + `router.py` `/admin/ingest`.
- Open questions for learner: (1) Keep the split `deploy-backend` / `deploy-all` actions (the prompt asked for a single `deploy`)? (2) Fix C3 with a `UNIQUE(payload_hash)` index before the cloud push?

### 2026-11-30 (later): Claude Opus 5.5 — enterprise-readiness review of Trip Buddy vs the design summary
- Changed: `infra/main.bicep` api `maxReplicas` 3 → 1 (in-memory `_THREAD_OWNERS`). No learner Python edited.
- Verified (ran): none. Python 3.12 exists at `~/.local/bin/python3.12` but has no project packages. | Read only: all of `api/` (graph, router, store, tools, rag, llminfo, users, main, booking agent, MCP server, tests, eval_generation).
- New findings (tutor these next, highest first):
  - **R1 (High) approval card ≠ LLM recommendation:** `planner` asks the LLM, then `build_plan_from_db` picks the stay itself: the **most expensive** one by default (`store.py:76-81`), the cheapest after any reject, and `max_budget` is ignored. Every re-plan after the first is identical.
  - **R2 (High) citation guardrail is invisible to the user:** planner tokens stream raw (`router.py:80-89`). The sanitized `reply` is only stored in state (`router.py:122-127` skips `planner`). Under `USE_MCP` the ToolMessage content shape may differ, so `_collect_retrieved_doc_ids` could strip every citation; this is plausible and needs a test.
  - **R3 (High) thread ownership is per process:** design §9 says the api must be stateless. After restart or scale-to-zero, the first caller claims any thread. Move the owner into graph state / checkpoint and check it with `aget_state`.
  - **R4 (High, = C3)** double booking: the local `save_booking` path has no replay check at all, and the A2A path does select-then-insert. Fix with a `UNIQUE (user_id, payload_hash)` index plus `ON CONFLICT`.
  - **R5 (High) the release gate does not gate the shipped prompt:** `eval_generation.py` uses its own copy of the prompt, has 5 cases (the target is 15–20), and the judge is the same model as the generator.
  - **R6 (Medium) observability not wired:** App Insights connection string is set but there is no OpenTelemetry SDK, no logging config, no request-id middleware, no token/latency/₹ logging, and no `docs/metrics.md`.
  - **R7 (Medium)** MCP HTTP auth: the client sends a Bearer token, the server never checks it, and `MCP_API_KEY` is not set in Bicep.
  - **R8 (Medium)** tests are unit-only: no fake-LLM graph run, no restart-resume test, no 401 tests, no idempotency test, no MCP contract test.
  - **R9 (Medium)** `/resume` body is `dict[str, Any]`: any unknown action counts as a reject. An empty `pending_ids` allows a blind resume.
  - **R10 (Low)** duplicated cost formula (`store.py` vs `tools.compute_trip_cost`); the `"GOA"` fallback and a None stay crash in `build_plan_from_db`; the misleading "memory sync will retry later" (`graph.py:424`, there is no retry); no ADRs (ADR-001…006); no migrations.
- Next step: tutor R1 + R2 (one sub-stage: `store.py` + `graph.py` + `router.py`), then R3/R4 (persistence sub-stage), then R5/R6.


### 2026-12-01: Claude Opus 5.5: agent prompts for review fixes R1–R10
- The learner chose to have Gemini implement the review fixes instead of tutoring them here. Wrote `docs/prompts/04`–`08` plus `docs/prompts/README.md` (index). Line numbers were checked against `24ca949`.
  - 04: R1, R2 and the single cost formula.
  - 05: R3, R4/C3 and R9 (optional signed approval token).
  - 06: R6 and R7.
  - 07: R8 tests, R10 cleanups and ADRs 001–006.
  - 08: R5 in tutor mode (the agent may refactor `graph.py`/`llminfo.py`, but `eval_generation.py` stays learner-authored).
- Prompts 04–07 grant "edit it for me" only for the files they list. That is the learner's explicit choice for this track.
- Nothing ran in this session; no code changed.
- Next step: run prompt 04 in Gemini, review its diff and Evidence Ledger, then 05 → 06 → 07 → 08. After 05 lands, set the api `maxReplicas` back to 3 (prompt 05 covers this).

### 2026-12-03: Claude Opus 5.5: check of Gemini's R1–R10 work (`9943143`, `3da737a`, `9d82656`)
- Gemini ran prompts 04–07 and committed and pushed them; the working tree is clean, and `main` equals `origin/main`. Gemini did not add a §10 entry; this entry covers its work.
- Verified (ran): built a clean Python 3.12 venv from `requirements.txt` (in the scratchpad, not the repo). Ran `pytest -q api/tests/` with a dummy `DATABASE_URL`: **32 passed, 1 skipped**. The skipped test is the Postgres concurrency/idempotency integration test, which needs `TEST_DATABASE_URL`. `compileall` passed.
- Read statically: `thread_owners` with `claim_thread`/`thread_owner` (R3); `UniqueConstraint` + `on_conflict_do_nothing` (R4); api `maxReplicas: 3`; ADRs 001–006; `docs/metrics.md`; 8 test files (33 tests).
- Still open:
  - **R5** (prompt 08, tutor mode): `eval_generation.py` has not changed since `216f5b8`, and there is no `build_planner_system_prompt` or `get_judge_llm` yet.
  - Run the `thread_owners` DDL and the `ux_bookings_user_payload` index in `psql`, locally and on Azure. Then run the skipped integration test against a throwaway database.
  - `npm run build`, `az bicep build` and the Docker builds have not run: this Mac has no Node, `az` or Docker.
  - Live end-to-end test, first Azure deploy, then teardown.
  - C2 (Entra, Phase 6c).
- New: `excersices/AWS-Capstone-Projects/ROADMAP_TO_MARCH.md` ranks P2–P23 from easiest to hardest, with dates to 1 Mar 2027. Trip Buddy close-out has the slot 3–6 Dec.
- Next step: R5 in tutor mode (prompt 08), the DDL + integration test, then the Azure deploy and teardown. Then P3 on 7 Dec.

### 2026-12-08/09: Claude Opus 5.5 (Claude Code desktop) on Windows — check of Gemini's 4–8 Dec work, then switch to interview prep
- Gemini added no §10 entries for 4–8 Dec; this entry covers its work. Commits `1f16700`…`44b046f`: P3 NPS Analyst built and migrated into `api/bots/nps_analyst/` (Track A unified platform, `core/streaming.py` + `core/bot_router.py`, master `TRACKER.md`), SQLite removed (Postgres + pgvector only), P2 Finance non-AI foundation (`faee3db`), NPS demo CSV + `NPS_SURVEY_PATH` in `main.bicep`.
- Verified (ran): fresh Python 3.13 venv from `requirements.txt` in the scratchpad; `pytest -q api/tests` with a dummy `DATABASE_URL` → **212 passed, 1 skipped** (skip = Postgres integration test).
- Found: P2 "AI Chunk 1" is marked ◐ "uncommitted for diff review" in `api/bots/finance_agent/TRACKER.md`, but none of its files exist and nothing is stashed. `yfinance` is imported lazily but missing from `requirements.txt`. Trip Buddy R5 eval and Azure `teardown` still pending.
- **Workflow change:** the learner has an EPAM AI Engineer face-to-face interview on Sat 12 Dec 2026. All build work is paused; progress lives in `EPAM_INTERVIEW_PREP.md` (repo root), and `AGENTS.md` "Start here" step 0 points there.
- Next step: Day 1 of interview prep (see `EPAM_INTERVIEW_PREP.md` §6). After the interview: P2 AI Chunk 1, add `yfinance`, Trip Buddy R5 + teardown.
