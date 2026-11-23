# Trip Buddy: design summary (18–19 Nov 2026)

Summary of the planning conversation, so implementation can start without repeating it.

## 1. Why Trip Buddy exists

- It is **practice, not a product**. It rehearses workflows, code and Azure infra before:
  - **Project A** (issue intelligence) and **Project B** (supervisor agent), from `claude-queries/resume-gap-azure-agentic-platform.md`, target interview-ready by 10 Feb 2027.
  - The **personalized AI tutor** for neuralascent.top.
- You write all the code. Claude tutors and reviews (CLAUDE.md learning mode).
- You design it your own way. The course scripts in `Notes/Trip-Buddy/` and the lesson page are **reference only**, not the blueprint.
- Order of work: system design → framework choices → build → host on Azure.

## 2. Earlier review (commit d10a127, "Trip Buddy HLD")

Added `AGENTS.md`, `AZURE_REPLACEMENTS.md`, `TRIP_BUDDY_HANDOFF.md`. No code. Open fixes:
- Handoff step 2 still mentions VM sizes; the VM option was superseded.
- Handoff's last line says "implement the managed Azure path"; reword to "learner implements, Claude tutors".
- Time-sensitive prices ($200 credit, B1ms ~US$12.41/month) need an "as of" date.
- Embedding choice (DeepInfra vs local Hugging Face) must be fixed before creating the pgvector column (dimension).
- Claude Code reads `CLAUDE.md`, not `AGENTS.md`.

## 3. Requirements

**Users:** only you for real, plus **2–3 seeded dummy users** to prove memory isolation.

**Functional (all must-have):**
- Travel Q&A chat
- RAG over travel notes, with citations
- Tools: destinations, stays, costs, weather
- MCP server for the tools
- A2A: one separate agent
- Short-term and long-term memory, personalization
- Seed data: use course notes as reference to create **50–80 quality travel docs** plus dummy user profiles and memories; load into PostgreSQL/pgvector
- Retrieval check: small test set, recall@k

**Non-functional:** interview demo grade, low cost, scale to zero is fine, data survives restarts (Postgres, not the container), secrets in Key Vault / Container Apps secrets, basic tracing.

**Out of v1:** real auth (Entra ID), document upload, AKS, APIM, multi-instance scaling.

## 4. Stack decisions

| Area | Choice | Reason |
|---|---|---|
| UI | **React** (AI-generated is fine), hosted on Static Web Apps | Real frontend/API split; learn React ↔ FastAPI |
| API | **FastAPI**, written by you, streaming via SSE | Interview value is in the backend |
| Agents | **LangGraph only** (not Foundry Agent Service for now) | Portable; teaches the agent loop, checkpoints, interrupts |
| DB | **PostgreSQL + pgvector** (Azure Database for PostgreSQL Flexible Server) | Not SQLite; one DB for relational + vectors |
| Retrieval | pgvector hybrid (you know BM25 + RRF already) | Save Azure AI Search for Project A |
| Hosting | Azure Container Apps (Consumption) | Scale to zero; IaC via Bicep/azd |
| Foundry | Stretch goal: port the booking agent later and compare | Gives both stories in interviews |

## 5. Agents and tools

Fewer agents is better. An agent is justified only when a task needs its own reasoning loop.

| Thing | Make it a | Why |
|---|---|---|
| Weather | **Tool on MCP** (weather API, e.g. Open-Meteo; check terms) | One call; web search (DuckDuckGo) gives unstructured text and no date forecast |
| Destinations, stays, costs | **Tools on MCP** | DB queries |
| Travel tips / seasonal info | **RAG** over the seeded docs | Forecasts only cover ~1–2 weeks; use month-by-month climate notes beyond that |
| Trip planner | **Main agent** (LangGraph) | Talks to the user, owns memory, delegates |
| Booking | **Separate agent over A2A** (own container) | Practises A2A as a "partner team's agent" |

- **MCP is justified** because two agents (planner and booking) share the same tools.
- **A2A agent needs no manual kick-off**: it's an always-deployed HTTP service with an Agent Card; scale-to-zero means a cold start on first call.
- **Supervisor pattern** (Project B) is optional here: add a research subagent only if v1 finishes early.

## 6. Request flow (locked)

Example: "Plan a 3-day budget trip to Goa for me, and book the cheapest stay."

1. **Load memory** (fixed node, not an LLM tool): preferences by exact lookup + relevant past-trip memories by semantic search, both scoped to `user_id`.
2. **Onboarding `interrupt()`** if preferences are missing: extract what the request already says (e.g. "budget"), ask only for the gaps. Skip → defaults. **Store the result either way** (`prefs_source = user | default`) so it is asked only once.
3. **Planner** calls MCP tools: weather or seasonal info, destinations, stays, RAG tips.
4. **Plan**: cost per person + season tradeoff (e.g. "30% cheaper in July, but monsoon").
5. **Approval `interrupt()`** with a **structured payload** (destination, dates, stay ID, cost breakdown, total). React shows a card with Approve / Reject.
6. **Reject + feedback** → back to step 3 (not to the start). Earlier tool results stay in state; the planner re-calls only what the feedback affects (cheaper → stays; new dates → weather + stays).
7. **Approve** → booking agent (A2A) books **exactly the approved payload** (bind approval to a payload hash, like your approval tokens).
8. **Save**: booking row, plus an LLM step that extracts new facts and memories into the Store.

`interrupt()` waits indefinitely (state is in the checkpointer). "User says nothing" means a Skip button, not a timeout.

## 7. Data and memory design

| Data | Where | How it's read |
|---|---|---|
| Users | `users` table, `user_id` UUID primary key; `display_name` is a label only | By ID, never by name (names aren't unique) |
| Conversation state | **LangGraph checkpointer** (Postgres), written automatically after every node | By `thread_id` |
| Preferences (facts) | **Store**, namespace like `("prefs", user_id)` | **Exact lookup**, no embedding |
| Past-trip memories | **Store** with semantic index, namespace `("memories", user_id)`; each row = text + embedding + `user_id` | **Semantic search filtered by `user_id`** (filter first, then rank) |
| Travel tips | Shared RAG table, **no `user_id`** | Hybrid search, same for all users |
| Bookings | `bookings` table (booking_id, user_id, stay_id, dates, total, payload_hash, status) | Plain SQL |

- One table with a `user_id` filter is enough; no per-user vector DB at this scale.
- Same split as U Guardian: public docs vs restricted cases.

## 8. Security rules

- `user_id` comes from login → FastAPI → graph **config**. The LLM **never** chooses it (no tool argument, no model output). Prevents "show me user 2's trips".
- v1 login: a dummy picker of the seeded users. Entra ID later.
- Bookings use the approved payload, not a fresh LLM guess.

## 9. Not decided yet (paused on purpose)

- **Deployable components** (`web`, `api`, `mcp-tools`, `booking-agent`, PostgreSQL): which steps each runs, what each talks to.
- **Where graph state lives for resume**: Approve can hit a different or freshly woken container, so state must be in the Postgres checkpointer and the `api` container must be stateless.
- Embedding provider and vector dimension.
- Weather API choice.

## 10. Learning plan across the capstone site

Source: https://balajiraghuram92.github.io/AWS-Capstone/ (23 projects). Practise first; **P7 (AI vendor risk assessor)** is the final test with full design → frameworks → Azure build.

| Priority | Projects |
|---|---|
| Do fully | P1 Trip Buddy, P11 LangGraph teams, P13 eval harness + release gate, P21 AI Tutor |
| Do, but deploy on Azure | P15–P18 (Container Apps, ACR, GitHub OIDC to Azure) |
| Skim / pick one | P2, P3, P8–P10, P12 |
| Optional | P4–P6, P19, P20, P22, P23 |
| Test | P7 capstone |

No project covers **A2A**; add it to P7 or drop it.

## 11. Progress (as of 23 Nov 2026)

### Done
- **UI built** (by Claude, on request): `Practice/app/`, React + TypeScript + Vite. Pushed in commit `9da8a3b` and updated in `1e20a06` (including SetupPanel, TracePanel, and multi-bot scaffolding).
  - Bot dropdown → `/bots/<id>`; bots listed in `src/config/bots.ts` (Trip Buddy ready; plus multi-bot week plan in `Practice/docs/`).
  - Demo user picker → `X-User-Id` header on every request.
  - Streaming chat (SSE), tool lines, Stop, New chat, approval card (Approve / Request changes), input card (Save / Skip).
  - Mock mode: `VITE_USE_MOCK=false` in `app/.env.development` (calls FastAPI on `localhost:8000` via Vite proxy).
  - Docker: nginx serves the build and proxies `/api/*` to `API_UPSTREAM` (buffering off for SSE).
- **API contract** in `Practice/api/README.md` (endpoints, events, interrupt shapes, rules).

### Container architecture agreed
- `web` container (nginx + React build, public) and `api` container (one FastAPI app, one router per bot, internal only) on Azure Container Apps. Same two images for every bot = uniform live testing.
- Tradeoff: bots share the api container's dependencies; a heavy bot can move to its own container later without UI changes.

### API layer plan (learner writes the code; tutor reviews; pseudocode + collapsible reference cards requested)
1. **Milestone 1 (Done):** FastAPI skeleton (`/api/health`, `/api/users` backed by portable PostgreSQL 18.7 `trip_buddy` DB on port `5433` via SQLAlchemy 2.0 + `psycopg` v3, `core/users.py`, `core/sse.py`, `bots/__init__.py`, `main.py`).
2. **Milestone 2 (Done):** DB-backed `places`, `stays`, `costs` tables seeded in PostgreSQL (`bots/trip_buddy/store.py`), user preferences persisted in `users.prefs` (`JSONB`), and `/chat` + `/resume` streaming onboarding (`input`) and booking (`approval`) interrupts to the live React UI (`VITE_USE_MOCK=false`).
3. **Milestone 3a (Done):** Real LangGraph `StateGraph` (`bots/trip_buddy/graph.py`) with 5 nodes (`load_memory → onboarding → planner → approval → book_trip`), conditional edge on approval (`approve` → `book_trip`, `reject` → `planner`), `interrupt()` + `Command(resume=...)`, `InMemorySaver` checkpointer, and confirmed bookings persisted to the PostgreSQL `bookings` table. `bots/trip_buddy/router.py` streams directly from `trip_graph.astream(..., stream_mode="updates")`.
4. **Milestone 3b/3c + Phase 0 & Phase 1 Code (Done & Committed in `c6757fb`):**
   - **Phase 0 fixes completed:** `core/llminfo.py` (`.removesuffix("/v1/messages")` + `_env()` + `embed_endpoint` fix + `load_dotenv(override=True)`), `bots/trip_buddy/store.py` (`// people` cost fix + `Travel` detail row), `bots/trip_buddy/graph.py` (`User preferences` in planner prompt + single-quoted f-string keys), `core/users.py` (`load_dotenv(override=True)`), and `Practice/requirements.txt` (`uvicorn[standard]`, `psycopg[binary]`, `langgraph-checkpoint-postgres`, `psycopg-pool`).
   - **Phase 1 code completed:** `bots/trip_buddy/rag.py` (`ingest_pending_tips()` locked batch indexer using `itertools.batched` + `with_for_update(skip_locked=True)` + CLI `__main__`), `core/users.py` (`require_admin` header check), `bots/trip_buddy/router.py` (`POST /admin/ingest` admin backfill endpoint), and `bots/trip_buddy/eval_rag.py` (18-case Vector-only vs Keyword-only vs Hybrid RRF `Recall@3` & `MRR@3` evaluator).
   - **Verified:** All 10 backend `.py` files pass `py_compile` and offline FastAPI/graph/eval imports; merge conflicts from `1e20a06` resolved cleanly.
5. **What's Next (Live testing deferred to final stage by learner choice):**
   - **Phase 1 DB execution (optional before or during final testing):** Paste expanded tips directly via `psql -d trip_buddy`, set `ADMIN_API_KEY` in `.env`, run batch ingestion + `eval_rag.py`.
   - **Phase 2 (`AsyncPostgresSaver` + `AsyncPostgresStore` + `payload_hash`):** See [`TRIP_BUDDY_PLANNER_HANDOFF.md`](./TRIP_BUDDY_PLANNER_HANDOFF.md) §6, alongside the 3-bot shared platform roadmap in [`docs/README.md`](./docs/README.md).

### Environment notes (Office Windows 11 machine)
- Native Windows 11 (no WSL or Docker on this machine); portable PostgreSQL 18.7 with **`pgvector 0.8.6` enabled** running on `127.0.0.1:5433`, database `trip_buddy`.
- DeepInfra is blocked on the office network; using **Azure AI Foundry** (`text-embedding-3-small` for embeddings + Claude Haiku for chat LLM).
- **Rule:** Always use **LangChain / LangGraph classes** (`AzureOpenAIEmbeddings`, `ChatAnthropic` / `AzureChatOpenAI`) for all embedding and LLM calls (centralized in `core/llminfo.py` with model-agnostic names like `enquire_llm` and `get_embeddings`, failing fast with `ValueError` on missing config)—never raw `httpx` calls or silent fallback replies.
- Python virtual environment for Trip Buddy is at `excersices/Lab-project/Practice/.venv` (Python 3.14, FastAPI, Uvicorn, SQLAlchemy 2.1, psycopg 3.3, pgvector 0.5, LangGraph 1.2, langchain-openai 1.8, langchain-anthropic 1.7).
- Learner preference: show **Why + pseudocode + terminologies first**, followed by a **collapsible `<details>` dropdown card** with the Python reference code so they can study the idioms and type the implementation themselves.

## 12. Next step (when resuming)

**Read [`TRIP_BUDDY_PLANNER_HANDOFF.md`](./TRIP_BUDDY_PLANNER_HANDOFF.md) first**—it reflects the verified 23 Nov 2026 state (Phase 0 code fixes complete, Phase 1 RAG ingestion/eval code complete, live DB/Azure testing deferred to final stage) plus the Phase 2–6 blueprint and [`docs/README.md`](./docs/README.md) multi-bot schedule.
