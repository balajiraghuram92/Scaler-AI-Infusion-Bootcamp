# Trip Buddy — Deep Technical Planner & Model Handoff

> **Purpose:** Self-contained technical specification, codebase audit, database state, phased roadmap (Phases 0–6), and high-leverage prompt playbook so a high-reasoning model (**GPT Luna 6 xHigh**, or **Gemini Hydrogen**) can immediately take over tutoring and reviewing Trip Buddy at maximum quality—zero repeated onboarding, zero lost invariants, zero broken assumptions.
>
> **Last verified:** 20 Nov 2026 (static audit + `py_compile` across all 9 API files, graph import smoke check, live PostgreSQL 18.7 schema/row inspection, git status check).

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

---

## 2. Verified Local Environment & Tooling (Windows 11 Office System)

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

### File Inventory (as of 20 Nov 2026)

| File | Lines | Responsibility | Status |
|---|---|---|---|
| `Practice/api/main.py` | 19 | FastAPI app, `/api/health`, `/api/users`, mounts `BOTS` under `/api/bots/{bot_id}` | Working (will add `lifespan` for `AsyncPostgresSaver` in Phase 2) |
| `Practice/api/bots/__init__.py` | 7 | Bot registry `[('trip-buddy', trip_buddy_router)]` | Working |
| `Practice/api/core/sse.py` | 5 | `sse(event)` -> `"data: {json}\n\n"` (`ensure_ascii=False`) | Working |
| `Practice/api/core/users.py` | 78 | SQLAlchemy `engine`/`SessionLocal`/`Base`/`User`, `get_db`, `list_users`, `get_current_user`, `save_user_prefs` | Working (minor: `load_dotenv(override=True)` on L11) |
| `Practice/api/core/llminfo.py` | 43 | Centralized Azure AI Foundry factories: `get_embeddings()` (`AzureOpenAIEmbeddings`) & `enquire_llm()` (`ChatAnthropic`) | **1 CRITICAL 404 BUG** (see Defect #1 below) |
| `Practice/api/bots/trip_buddy/store.py` | 134 | `Booking`/`Place`/`Stay`/`Cost` ORM models, `find_place_in_message`, `build_plan_from_db`, `save_booking` | **1 MATH BUG + 1 DISPLAY GAP** (see Defect #2) |
| `Practice/api/bots/trip_buddy/rag.py` | 134 | `TravelTip`/`UserMemory` ORM (`Vector(768)`, `TSVECTOR`), `embed_texts`, `index_unembedded_trips`, `search_travel_tips` (RRF), `search_user_memories`, `save_user_memory` | Compiles; minor leftover imports (see Hygiene #4) |
| `Practice/api/bots/trip_buddy/graph.py` | 190 | 5-node LangGraph `StateGraph` (`load_memory → onboarding → planner → approval → book_trip`), conditional edge on approval, `InMemorySaver` | **1 PROMPT GAP + quote compatibility** (see Defect #3) |
| `Practice/api/bots/trip_buddy/router.py` | 117 | `POST /chat` & `POST /resume` streaming `trip_graph.astream(..., stream_mode="updates")` as SSE | Compiles; minor unused import/typo (see Hygiene #5) |
| `Practice/requirements.txt` | 10 | Python dependency list | Minor extras cleanup (see Hygiene #7) |
| `Practice/app/` (React + TS + Vite) | — | Pre-built UI (`types.ts`, `httpClient.ts`, `mockClient.ts`, `UserContext.tsx`, `useChat.ts`, `InterruptCard.tsx`, `vite.config.ts`, `nginx/default.conf.template`, `Dockerfile`) | Complete; `VITE_USE_MOCK=false` already set |

### Audited Defect List (Exact File & Line References — Verified 20 Nov 2026)

#### A. Must-Fix Bugs Before First Live Smoke Test (Phase 0)
1. **[CRITICAL — 404 Runtime Error] `api/core/llminfo.py` lines 8–9 & 39:**
   - **Bug:** `.removesuffix("/v1/messages")` was accidentally placed on line 8 (`emded_endpoint`) instead of line 9 (`haiku_endpoint`). Because `AZURE_HAIKU_ENDPOINT` in `.env` already ends with `/anthropic/v1/messages` and `ChatAnthropic` automatically appends `/v1/messages`, `base_url=haiku_endpoint` will POST to `.../anthropic/v1/messages/v1/messages` and fail with **HTTP 404**.
   - **Fix:**
     - L3: `load_dotenv(override=True)`
     - L8: `emded_endpoint = (os.getenv("AZURE_OPENAI_ENDPOINT") or "").strip().rstrip("/")`
     - L9: `haiku_endpoint = (os.getenv("AZURE_HAIKU_ENDPOINT") or "").strip().rstrip("/").removesuffix("/v1/messages")`
     - L10–11: safely strip (`(os.getenv(...) or "").strip()`) so `None` doesn't exist before `if not ...`.
2. **[CRITICAL — Cost Math & Card Breakdown Bug] `api/bots/trip_buddy/store.py` line 77 & lines 89–100:**
   - **Bug:** Line 77 has `stay_share = (rooms * stay.room_price_per_night * nights)` — missing **`// people`**. With default `people=2`, every person is charged 100% of the room instead of 50%.
   - **Fix L77:** `stay_share = (rooms * stay.room_price_per_night * nights) // people`
   - **Display Gap L89–100:** `per_person` includes `cost.travel_cost_per_person`, and `interrupt["details"]` lists Destination, Stay, and Food & local spend, but omits the Travel row (`{"label": f"Travel ({cost.travel_mode})", "value": f"₹{cost.travel_cost_per_person} per person"}`). Add it so the card's line items sum cleanly to `total`.
3. **[LOGIC — Personalization Ignored + Quote Portability] `api/bots/trip_buddy/graph.py` lines 117–125:**
   - **Bug:** `load_memory` and `onboarding` put `prefs` into `TripState`, but `planner()`'s `prompt` (L117–124) never passes `User preferences: {state.get('prefs', {})}` to Claude Haiku! Add `f"User preferences: {state.get('prefs', {})}\n"` to `prompt` so food/pace/avoid preferences actually shape the recommendation.
   - **Portability L119 & L122:** Nested double quotes inside double-quoted f-strings (`state.get('message', "")` and `state.get("feedback", "")`) work in local Python 3.14 (PEP 701) but break on Python 3.11 Docker images; change inner quotes to single quotes (`''`).

#### B. Cleanup / Hygiene Items (Fix in Phase 0)
4. **`api/bots/trip_buddy/rag.py` L1, L5, L49, L75, L119, L124:**
   - Remove unused `import os` (L1) and unused `import httpx` (L5) so `rag.py` obeys `AGENTS.md` cleanly.
   - Optional tidy: rename `index_unembedded_trips` -> `index_unembedded_tips`; remove stray space before `.` on L124 (`UserMemory.embedding.cosine_distance`); optionally use `get_embeddings(dimensions=EMBED_DIM).embed_query(query)` for single query embeddings on L75 and L119.
5. **`api/bots/trip_buddy/router.py` L3, L43, L100, L114:**
   - Remove unused `import uuid` (L3); optional rename `_steam_graph` -> `_stream_graph`.
6. **`api/core/users.py` L11:** Change `load_dotenv()` -> `load_dotenv(override=True)` so restarted shells/uvicorn always pick up `.env` edits.
7. **`Practice/requirements.txt`:** Use `uvicorn[standard]` and `psycopg[binary]`, and remove direct `httpx` once `rag.py` removes `import httpx` (until Phase 3 Open-Meteo weather tool re-adds `httpx` intentionally for non-LLM REST calls).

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

### Phase 0 (START HERE): Fix the 3 Bugs + First Live End-to-End Smoke Test
- **Goal:** Prove the full stack (React -> FastAPI -> Postgres/pgvector -> Azure OpenAI Embeddings -> Hybrid RRF -> Azure Claude Haiku -> LangGraph `interrupt()` -> Postgres `bookings` & `user_memories` -> LangSmith trace) works end-to-end.
- **Steps:**
  1. Tutor the learner through applying Must-Fix #1 (`llminfo.py`), #2 (`store.py`), #3 (`graph.py`), and Cleanup #4–7 (`rag.py`, `router.py`, `users.py`, `requirements.txt`).
  2. Run `py_compile` + graph import check.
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
  8. **Git Checkpoint:** Once Phase 0 passes, help the learner stage & commit all Milestone 1–3b/3c files cleanly—explicitly checking `git status` first to guarantee `.env` is NOT staged.

### Phase 1: Expand RAG Corpus (50–80 Docs) + Seeded Memories + Retrieval Evaluation (`Recall@k`)
- **Design Doc Target:** Section 3 (`50–80 quality travel docs`, `2–3 seeded dummy users with memories`, `small test set, recall@k`).
- **Implementation:**
  1. Run the `INSERT INTO travel_tips ...` SQL **directly in `psql`** (`-d trip_buddy`) to expand `travel_tips` from 19 to **50–80 distinct, high-signal travel docs** (`ON CONFLICT (doc_id) DO NOTHING`, `embedding` left `NULL` so `ingest_pending_tips()` embeds only new rows via Azure)—do **not** store seed `.sql` or hardcoded data files in the repo code. Cover: month-by-month weather/monsoon nuances across all 10 places, neighborhood/area tradeoffs (quiet vs party, family vs backpacker), vegetarian/local food guides, transport options (train vs flight vs overnight bus), packing/safety rules, and group-size cost rules.
  2. Seed 2–3 realistic past-trip memories each for `Asha` and `Ravi` directly via `AsyncPostgresStore` (once Phase 2 Store is wired, using a one-off CLI command—not committed seed data in app code—e.g., Asha prefers quiet South Goa / vegetarian cafés / dislikes long winding drives; Ravi prefers budget hostels / trekking / adventure rafting).
  3. Create `api/bots/trip_buddy/eval_rag.py` with **15–20 labeled test queries** (`query`, `place_id`, `expected_doc_ids`) that benchmarks **Vector-only (`pgvector`) vs Keyword-only (`ts_rank`) vs Hybrid RRF** using **`Recall@3`** and **`MRR`**, plus an automated **cross-user isolation assertion** verifying Asha's query never leaks Ravi's memories (and vice versa).
- **Acceptance:** `Recall@3` and `MRR` printed cleanly; RRF >= single-mode baselines; isolation assertion passes 100%.

### Phase 2: Stateless Persistence (`AsyncPostgresSaver`) + Payload Hash Binding (`payload_hash`)
- **Architectural Why:** `InMemorySaver()` stores graph checkpoints in process RAM. On Azure Container Apps (scale-to-zero or multiple instances), clicking **Approve** hits a fresh container and loses the paused thread. State must live in PostgreSQL.
- **Packages to Install (`Practice\.venv`):** `pip install langgraph-checkpoint-postgres psycopg-pool` (and update `Practice/requirements.txt`).
- **Key Implementation Details & Traps:**
  1. Refactor `api/bots/trip_buddy/graph.py` to export `build_trip_graph(checkpointer)` instead of hardcoding `InMemorySaver()`.
  2. Add FastAPI `lifespan` in `api/main.py`:
     - Convert `DATABASE_URL` from `postgresql+psycopg://` to `postgresql://` for `psycopg_pool.AsyncConnectionPool`.
     - **CRITICAL TRAP:** `AsyncConnectionPool` MUST pass `kwargs={"autocommit": True, "prepare_threshold": 0}` (without `autocommit=True`, `await checkpointer.setup()` fails on `CREATE INDEX CONCURRENTLY`; without `prepare_threshold=0`, pooled connections fail on prepared statement collisions).
     - Call `await checkpointer.setup()` once at startup, compile `trip_graph = build_trip_graph(checkpointer)`, and inject/expose it cleanly to `router.py` (e.g., via `request.app.state.trip_graph` or a shared accessor).
  3. **CRITICAL LANGGRAPH `interrupt()` TRAP:** When LangGraph resumes a paused node, **it re-executes that node from its top line**. Verify NO side-effecting DB write (`save_user_prefs`, `save_booking`, `save_user_memory`) ever executes *before* `interrupt(...)` inside any node.
  4. **Cryptographic Payload Binding:**
     - `ALTER TABLE bookings ADD COLUMN IF NOT EXISTS payload_hash TEXT;`
     - In `store.py`, compute `payload_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()` and embed it in `interrupt["payload"]["payload_hash"]` (or top-level and verified in `book_trip` against recomputed SHA-256). Store `payload_hash` in `bookings`.
- **Adversarial Verification:** Start chat -> pause at Approval card -> **`Ctrl+C` and restart `uvicorn`** -> click **Approve** in React -> booking succeeds from Postgres checkpoint tables and `bookings.payload_hash` matches the approved payload!

### Phase 3: Live Weather Tool (Open-Meteo) + True Tool-Calling Agent Loop (`bind_tools`) + Real Token Streaming
- **Architectural Why:** Currently `planner` unconditionally queries one stay and passes a static prompt to `enquire_llm`. Real agentic planning lets the LLM choose tools (`get_weather`, `search_stays`, `compute_trip_cost`, `search_travel_tips_tool`), preserves earlier tool results across reject/re-plan cycles, and streams real LLM tokens instead of artificial `asyncio.sleep(0.03)` word-splitting.
- **Implementation:**
  1. Create `api/bots/trip_buddy/tools.py` with LangChain `@tool` functions:
     - `get_weather(place_id: str, days: int = 3)` calling Open-Meteo (`https://api.open-meteo.com/v1/forecast`, free, no API key, lat/lon dictionary for all 10 places; note in docstring/system prompt that forecasts cover ~14–16 days, so trips beyond 2 weeks fall back to seasonal RAG tips). *(External weather REST API is fine with `httpx`; only LLM/embedding calls are strictly LangChain-only.)*
     - `lookup_destination(place: str)`
     - `search_stays(place_id: str, max_price: int | None = None)`
     - `compute_trip_cost(travel_cost_per_person, room_price_per_night, daily_spend_per_person, people, nights)`
     - `search_travel_tips_tool(query: str, place_id: str | None = None)`
  2. Refactor `core/llminfo.py` to expose `get_llm(max_tokens: int = 500)` returning `ChatAnthropic` (reused by `enquire_llm`).
  3. Upgrade `graph.py` `planner` to a ReAct tool loop (`get_llm().bind_tools(TOOLS)` + `ToolNode` / conditional tool edge, producing structured plan details + `interrupt()` approval card). On `reject`, `MessagesState` retains prior `weather` and `tips` tool outputs so the LLM only re-calls `search_stays` / `compute_trip_cost` when user asks for cheaper stays.
  4. Upgrade `router.py` to `astream(..., stream_mode=["messages", "updates"])`: emit `token` SSE events directly from `AIMessageChunk` text deltas (no fake sleep) and emit matching `tool` `start`/`end` events for tool calls (`ToolMessage` / `tool_calls`).

### Phase 4: MCP Server (`mcp-tools`)
- **Reference:** `excersices/Lab-project/Notes/Trip-Buddy/trip_mcp_server.py`.
- **Justified Because:** Both the **Trip Planner** and **Booking Agent** (Phase 5) share the exact same database lookup and cost/weather tools.
- **Implementation:**
  - Create `api/mcp_tools/server.py` using `FastMCP` backed by PostgreSQL (NOT in-memory SQLite!) exposing `lookup_destination`, `search_stays`, `compute_trip_cost`, `get_weather`, `search_travel_tips`, plus resources (`trips://destinations`, `trips://place/{place_id}`).
  - Install `langchain-mcp-adapters` and connect `graph.py` via `MultiServerMCPClient` (stdio locally; streamable-HTTP/SSE when containerized).

### Phase 5: Separate Booking Agent Over A2A
- **Reference:** `excersices/Lab-project/Notes/Trip-Buddy/trip_14_a2a_client_demo.py` & `trip_15_a2a_agent.py`.
- **Implementation:**
  - Build standalone FastAPI service `api/booking_agent/main.py` (port `8001` locally, separate Container App on Azure) serving `GET /.well-known/agent.json` (Agent Card) and task endpoint (`POST /tasks/send` or JSON-RPC) that validates `payload_hash`, verifies `stay_id` & price against Postgres/MCP, inserts into `bookings`, and returns the confirmation code.
  - Update `book_trip` node in `graph.py` to invoke `BOOKING_AGENT_URL` over A2A (via `httpx.AsyncClient` — external HTTP service call, NOT an LLM call).

### Phase 6: Containerization & Azure Deployment
- **References:** `AZURE_REPLACEMENTS.md`, `TRIP_BUDDY_HANDOFF.md`, `Practice/app/Dockerfile`, `Practice/app/nginx/default.conf.template`.
- **Implementation:**
  1. Create `api/Dockerfile` (Python 3.12+ slim, installs `requirements.txt`, runs `uvicorn main:app --host 0.0.0.0 --port 8000`) and `Practice/docker-compose.yml` (`pgvector/pgvector:pg17`, `api`, `web`, `mcp-tools`, `booking-agent`) for local container verification on personal PC.
  2. Azure Deployment:
     - **Set a Budget Alert FIRST** in Azure Cost Management (trial $200/30-day credits; confirm B1ms PostgreSQL SKU and free-service eligibility in account).
     - **Azure Database for PostgreSQL Flexible Server:** allow-list `vector` in `azure.extensions`, connect with `?sslmode=require`.
     - **Azure Container Apps (Consumption, scale-to-zero):** `web` (external ingress, `API_UPSTREAM` pointing to internal `api`), `api` (internal ingress), plus `mcp-tools` and `booking-agent` (internal). Note: images can be built remotely with `az acr build` even without local Docker.
     - Store secrets in Azure Key Vault / Container Apps Secrets; prefer Managed Identity where supported.

---

## 7. Ready-to-Use Prompt Playbook (Engineered for GPT Luna 6 xHigh)

Copy and paste the exact prompt matching what you are doing in your new **GPT Luna 6 xHigh** (or **Gemini Hydrogen**) session:

### Prompt 1 — Fresh Session Kickoff (Use to Start Phase 0)
> Read `AGENTS.md`, `CLAUDE.md`, `excersices/Lab-project/Practice/TRIP_BUDDY_PLANNER_HANDOFF.md`, and `excersices/Lab-project/Practice/api/README.md`.
>
> Strictly follow Section 1 of `TRIP_BUDDY_PLANNER_HANDOFF.md`:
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
>
> Output **Must-Fix**, **Should-Fix**, and an explicit **Evidence Ledger** (Ran & Passed / Read Statically / Untested). Do NOT edit my `.py` files.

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
> - **Verify zero `.env` secret values appear in any markdown file.**

---

## 8. Current Git Working Tree Snapshot (as of 20 Nov 2026)

Recent commits (`git log --oneline -6`):
- `b2b71fd` Stop tracking `.env`
- `1a7b2c7` Added `.env` to ignore category
- `943add5` Track Trip Buddy progress and move docs into Practice/
- `585c22c` Add Trip Buddy design summary and move requirements.txt
- `9da8a3b` Add help-bots React UI and FastAPI contract for Trip Buddy
- `d10a127` Trip Buddy HLD

Uncommitted changes (`git status -s`):
- **Modified:** `AGENTS.md`, `CLAUDE.md`, `excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md`, `excersices/Lab-project/Practice/api/bots/__init__.py`, `excersices/Lab-project/Practice/api/core/users.py`, `excersices/Lab-project/Practice/app/.env.development`, `excersices/Lab-project/Practice/requirements.txt`
- **Untracked:** `excersices/Lab-project/Practice/TRIP_BUDDY_PLANNER_HANDOFF.md`, `excersices/Lab-project/Practice/api/main.py`, `api/core/sse.py`, `api/core/llminfo.py`, `api/bots/trip_buddy/{store,rag,graph,router}.py`

> **Commit Discipline:** Make a clean commit right after **Phase 0** passes live testing. Always inspect `git status` beforehand and verify `.env` is NOT listed.

---

## 9. Related Repository Docs Map

- [`AGENTS.md`](../../../AGENTS.md) — Mandatory coding/architecture rules (LangChain-only for LLM & embeddings, fail-fast `ValueError`, Azure guidance pointer).
- [`CLAUDE.md`](../../../CLAUDE.md) — Repo-wide tutor rules & progress tracker (Session 1, Session 2, Trip Buddy).
- [`AZURE_REPLACEMENTS.md`](../../../AZURE_REPLACEMENTS.md) — AWS-to-Azure mapping & learning priorities (guidance only, not a checklist).
- [`TRIP_BUDDY_HANDOFF.md`](../../../TRIP_BUDDY_HANDOFF.md) — Original Azure cloud hosting & cost planning decisions ($200 trial credit notes, managed Azure Container Apps + Postgres Flexible Server).
- [`TRIP_BUDDY_DESIGN_SUMMARY.md`](./TRIP_BUDDY_DESIGN_SUMMARY.md) — High-level product requirements, data/memory split, request flow, and capstone project map.
- [`api/README.md`](./api/README.md) & [`app/README.md`](./app/README.md) — Frontend <-> backend wire contract and local/Docker run guide.
- [`excersices/Lab-project/Notes/Trip-Buddy/`](../Notes/Trip-Buddy/) — Course reference scripts (reference only, NOT the architecture blueprint).
