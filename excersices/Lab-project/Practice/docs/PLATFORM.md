# Help Bots platform: the shared app and API layers

Written 23 Nov 2026. This is the layer that **Trip Buddy, Finance Agent and NPS Agent share**. The goal: adding a bot means adding **one folder** and **one line** in each layer. Everything else is reused.

> Tutor rules apply (see `AGENTS.md`). The learner writes all `api/**/*.py`. The UI in `app/` is AI-generated, so agents may edit it.

## 1. The rule in one picture

```
Browser  ──►  app/ (one React UI)  ──►  /api/<bot-id>/chat | /resume  ──►  api/bots/<bot_folder>/router.py  ──►  that bot's LangGraph graph
                    ▲                                                            │
                    └──────────── same SSE events + same interrupt cards ◄───────┘
```

| Bot | UI entry (`app/src/config/bots.ts`) | API route prefix | Python folder |
|---|---|---|---|
| Trip Buddy | `id: "trip-buddy"` | `/api/trip-buddy` | `api/bots/trip_buddy/` |
| Finance Agent | `id: "finance-agent"` | `/api/finance-agent` | `api/bots/finance_agent/` |
| NPS Agent | `id: "nps-agent"` | `/api/nps-agent` | `api/bots/nps_agent/` |

**Naming rule:** bot id = folder name with `_` → `-`. Python packages can't contain `-`, and URLs conventionally use `-`, so this is the one translation.

**Reserved ids:** `health` and `users` are already `/api/health` and `/api/users`, so no bot may use them.

## 2. What is shared vs per bot

| Layer | Shared (write once) | Per bot (the only difference) |
|---|---|---|
| UI | Chat panel, composer, steps, interrupt cards (approval + input), trace modal, session modal, users | One entry in `bots.ts` (name, tagline, suggestions, capabilities) |
| API entry | `main.py`: `/api/health`, `/api/users`, mounts every bot | One line in `bots/__init__.py` |
| API core | `core/users.py` (X-User-Id → `User`), `core/sse.py`, `core/llminfo.py` (models), **`core/streaming.py`** (graph → SSE events), **`core/bot_router.py`** (`/chat` + `/resume`) | `bots/<folder>/router.py` (about 3 lines) |
| Agent logic | — | `bots/<folder>/graph.py`, tools, schemas, store, prompts |
| Data | One Postgres DB (`trip_buddy` on 5433, pgvector), one `users` table | Tables prefixed by bot: `trip_*` (existing names stay), `fin_*`, `nps_*` |

### The contract every bot must follow (unchanged from `api/README.md`)
- Requests: `POST /api/<bot-id>/chat` `{thread_id, message}` and `POST /api/<bot-id>/resume` `{thread_id, interrupt_id, resume}`. Header `X-User-Id`.
- Events: `token`, `tool` (start/end), `interrupt`, `error`, `done`. **Always end with `done` or `error`.**
- Interrupt kinds: `approval` (details rows + total + payload) and `input` (fields + allow_skip). **No new kinds**: both new bots fit these two cards.
- The final node of every graph returns `{"reply": "<text>"}`. The shared streamer streams that text as `token` events.
- `user_id` comes **only** from the header → `config["configurable"]["user_id"]`. Never from the LLM.

## 3. Platform tasks (do these once, before the new bots)

These are **S1–S6** in `docs/README.md`. Learner writes the Python, tutor reviews.

### S1. Move bot routes from `/api/bots/<id>` to `/api/<id>`
- **Why:** you asked for `/api/trip-buddy` and `/api/nps-agent`. Shorter, and the route matches the folder.
- **Touch:** `api/main.py` (prefix), `app/src/api/httpClient.ts` lines 70 and 79 (`/bots/${id}` → `/${id}`), the comment at the top of `app/src/config/bots.ts`, `api/README.md`. The Vite proxy (`/api` → `:8000`) doesn't change.
- **Do it in one commit:** if the API and UI disagree, every request 404s.

### S2. Extract the streamer into `core/streaming.py`
- **Why:** `bots/trip_buddy/router.py` lines 34–90 (`_stream_text`, `_stream_graph`) have nothing Trip-Buddy-specific except `trip_graph`. Pass the graph in as a parameter and every bot reuses it. This is **dependency injection**.
- **Names:** `CompiledStateGraph` (type hint), `graph.astream(..., stream_mode="updates")`, `"__interrupt__"`, `AsyncGenerator`.

### S3. Router factory `core/bot_router.py`
- **Why:** `/chat` and `/resume` are identical for every bot. One function builds them, so each bot's `router.py` shrinks to 3 lines, and **the only per-bot difference is the folder name and its graph**.
- **Names:** `APIRouter`, closures (a function that defines routes inside another function), `Depends(get_current_user)`, `StreamingResponse`.

### S4. `get_chat_model()` in `core/llminfo.py`
- **Why:** the new bots need the **model object**, not just a string reply. Structured output (`.with_structured_output(Schema)`) and tool calling (`.bind_tools([...])`) are methods on `ChatAnthropic`. `enquire_llm` stays for Trip Buddy.
- Keep the name model-agnostic, fail fast with `ValueError`, and make `max_tokens` a parameter: 250 is too small for an NPS brief.

### S5. One shared checkpointer
- **Why:** every graph needs a checkpointer for `interrupt()` and `Command(resume=...)`. Today Trip Buddy uses `InMemorySaver`. Put a single one in `core/checkpoint.py` so Trip Buddy Phase 2 (`AsyncPostgresSaver`) upgrades all three bots at once.

### S6. Register the new bots in the UI
- Add `finance-agent` and `nps-agent` to `bots.ts` with `status: "coming-soon"` first, and flip them to `"ready"` when their step F0/N0 works. The AI-generated UI can do this; ask Claude.
- **Optional UI upgrade:** render Markdown in assistant bubbles (`react-markdown` + `remark-gfm`). The NPS brief and the Buy/Hold/Sell memo have tables and headings. Without this they show as raw `|` and `#` characters.

## 4. Reference code (for S1–S3; try first)

<details><summary>Reference: core/streaming.py (S2)</summary>

```python
import asyncio
import re
from collections.abc import AsyncGenerator
from typing import Any

from core.sse import sse
from core.users import User


async def _stream_text(text: str) -> AsyncGenerator[str, None]:
    for chunk in re.split(r"(\s+)", text):
        if chunk:
            await asyncio.sleep(0.02)
            yield sse({"type": "token", "text": chunk})


async def stream_graph(graph: Any, graph_input: Any, thread_id: str, user: User) -> AsyncGenerator[str, None]:
    """Run any compiled LangGraph graph and translate its updates into the UI's SSE events."""
    config = {"configurable": {"thread_id": thread_id, "user_id": str(user.user_id)}}
    try:
        async for chunk in graph.astream(graph_input, config, stream_mode="updates"):
            for node_name, node_output in chunk.items():
                if node_name == "__interrupt__":
                    for intr in node_output:
                        yield sse({"type": "interrupt", "interrupt": intr.value})
                    continue
                yield sse({"type": "tool", "name": f"node:{node_name}", "status": "start"})
                yield sse({"type": "tool", "name": f"node:{node_name}", "status": "end"})
                if isinstance(node_output, dict) and node_output.get("reply"):
                    async for ev in _stream_text(node_output["reply"]):
                        yield ev
        yield sse({"type": "done"})
    except Exception as e:  # always unlock the UI
        yield sse({"type": "error", "message": str(e)})
```
</details>

<details><summary>Reference: core/bot_router.py (S3) and a bot's 3-line router.py</summary>

```python
# core/bot_router.py
from typing import Any
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from langgraph.types import Command
from pydantic import BaseModel

from core.streaming import stream_graph
from core.users import User, get_current_user

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


class ChatRequest(BaseModel):
    thread_id: str
    message: str


class ResumeRequest(BaseModel):
    thread_id: str
    interrupt_id: str
    resume: dict[str, Any]


def build_bot_router(graph: Any) -> APIRouter:
    router = APIRouter()

    @router.post("/chat")
    async def chat(req: ChatRequest, user: User = Depends(get_current_user)) -> StreamingResponse:
        return StreamingResponse(stream_graph(graph, {"message": req.message}, req.thread_id, user),
                                 media_type="text/event-stream", headers=SSE_HEADERS)

    @router.post("/resume")
    async def resume(req: ResumeRequest, user: User = Depends(get_current_user)) -> StreamingResponse:
        return StreamingResponse(stream_graph(graph, Command(resume=req.resume), req.thread_id, user),
                                 media_type="text/event-stream", headers=SSE_HEADERS)

    return router
```

```python
# bots/nps_agent/router.py   (identical shape for every bot)
from bots.nps_agent.graph import nps_graph
from core.bot_router import build_bot_router

router = build_bot_router(nps_graph)
```
</details>

<details><summary>Reference: bots/__init__.py and main.py (S1)</summary>

```python
# bots/__init__.py
from fastapi import APIRouter
from bots.trip_buddy.router import router as trip_buddy_router
from bots.finance_agent.router import router as finance_agent_router
from bots.nps_agent.router import router as nps_agent_router

# bot id = folder name with "_" -> "-"
BOTS: list[tuple[str, APIRouter]] = [
    ("trip-buddy", trip_buddy_router),
    ("finance-agent", finance_agent_router),
    ("nps-agent", nps_agent_router),
]
```

```python
# main.py (last lines)
RESERVED = {"health", "users"}
for bot_id, bot_router in BOTS:
    if bot_id in RESERVED:
        raise ValueError(f"Bot id {bot_id!r} clashes with a core route")
    app.include_router(bot_router, prefix=f"/api/{bot_id}", tags=[bot_id])
```

Stretch: auto-discover the folders with `pkgutil.iter_modules(bots.__path__)` + `importlib.import_module`. An explicit list is easier to read, so keep it until you have 5+ bots.
</details>

**Verify S1–S3:** `uvicorn main:app --reload --port 8000`, open `http://localhost:8000/docs`, and check that `/api/trip-buddy/chat` and `/api/trip-buddy/resume` are listed. Then run one Trip Buddy chat from the UI (`VITE_USE_MOCK=false`). It must behave exactly as before. **That is the refactor test: no behaviour change.**

## 5. Shared dependencies to add (`Practice/requirements.txt`)

| Package | Used by | Note |
|---|---|---|
| `pandas` | NPS (all maths), Finance (ratio tables) | Check that it installs on Python 3.14 |
| `yfinance` | Finance (price + fundamentals, no API key) | Unofficial Yahoo wrapper; cache results (see Finance design) |
| `langchain-tavily` | Finance news (`TavilySearch`) | Needs `TAVILY_API_KEY` in `.env` |
| `pytest` | Tool unit tests, no LLM | Dev only |

New `.env` key names: `TAVILY_API_KEY`, optional `NPS_SURVEY_PATH`. Never print the values.

---

## 6. Roadmap Feature (`S7`): Unified Multi-Bot LangGraph Auto-Router (Supervisor + Specialist Subgraphs)

Recorded 03 Dec 2026. Instead of forcing the user to pick a bot from a sidebar (`Trip Buddy` vs. `NPS Analyst` vs. `Finance Agent`), compose independently tested specialist graphs behind a single **parent LangGraph router node**:

```
Browser (1 unified chat)
   │
   ▼  /api/assistant/chat | /resume
Parent Router Graph (route_intent)
   ├──► trip_buddy_subgraph   (TripState + travel/booking tools)
   ├──► nps_analyst_subgraph  (NPSState + pandas/Decimal analytics)
   ├──► finance_agent_subgraph(FinanceState + market/memo tools)
   └──► general_help          (zero-token capability/clarification reply)
```

### Build Order (Subgraphs, Never a Monolith)
1. **Build & verify each bot standalone first** (Trip Buddy + P3 NPS Analyst + P2 Finance Agent), with its own isolated state, unit tests, and evals.
2. **Mount compiled graphs as LangGraph Subgraphs** under a unified `/api/assistant` supervisor graph rather than stuffing all nodes/tools into one flat file.

### Senior / Staff Invariants Required for `S7`
1. **State & Prompt Isolation:** Keep per-bot `TypedDict` states, scoped tool allow-lists, and immutable `SystemMessage`s inside each subgraph (preserving Anthropic `thinking` signatures and prompt caching — never dump 15+ cross-domain tools into one prompt).
2. **Sticky `active_bot` & `interrupt()` Propagation:** Store `active_bot` in thread state so follow-ups (*"make it cheaper"*, *"show Detractor callbacks"*) stay in the active domain unless the user explicitly switches; `Command(resume=...)` must resume straight into the interrupted subgraph without re-running the router.
3. **Two-Tier Confidence-Gated Routing:** Fast deterministic/sticky/greeting match (`0 ms`, `0` tokens) → lightweight structured classifier (`bot: Literal[...]`, `confidence: float`); ask a 1-line clarifying question on low confidence instead of misrouting into a heavy workflow.
4. **Domain RBAC & Observability:** Enforce per-user bot permissions before dispatching to a subgraph (e.g., internal `NPS` / `Finance` access vs. consumer `Trip Buddy`) and emit `routed_bot` in OpenTelemetry spans + SSE `node:` events so the UI shows which specialist took over.
5. **Two-Layer Memory Segregation (`S8` — Isolated Working State + Selective Cross-Bot Memory):** Back everything with the same PostgreSQL + `pgvector` DB and `user_id` / `thread_id`, but never share raw `state["messages"]` across bots (avoids `thinking`-block signature mismatches and context poisoning). Instead:
   - **`AsyncPostgresSaver` (checkpointer):** Strictly isolated working state per subgraph.
   - **`AsyncPostgresStore` (pgvector long-term memory):** Partitioned by namespace tuple — `("profile", user_id)` (shared traits), `("memories", user_id, "shared")` (curated, PII/policy-approved cross-bot facts retrieved above a similarity threshold), and `("memories", user_id, "<bot>")` (domain-private episodic memory).
