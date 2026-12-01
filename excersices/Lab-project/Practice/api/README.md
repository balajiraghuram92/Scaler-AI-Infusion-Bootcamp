# api: FastAPI backend (you write this)

One FastAPI app serves every help bot. Each bot is its own package with its own router,
mounted under `/api/bots/<bot-id>`. The React app in `../app` already speaks the contract below.

## Suggested layout

```
api/
  main.py              # create the FastAPI app; /api/health, /api/users; include each bot's router
  core/
    config.py          # settings from env vars (DB URL, model keys); never hard-code secrets
    users.py           # dependency that reads X-User-Id and checks the user exists
    sse.py             # helper: turn your events into "data: {json}\n\n" lines
  bots/
    trip_buddy/
      router.py        # APIRouter with POST /chat and POST /resume
      graph.py         # the LangGraph graph (nodes, edges, interrupts)
      ...              # tools / MCP client, memory, prompts
  requirements.txt
  Dockerfile
```

Bot id in the UI (`trip-buddy`) = the URL segment. The Python package can use `trip_buddy`.

## Contract

All paths are under `/api`. The browser calls the same origin; Vite (dev) or nginx (Docker/Azure)
forwards `/api/*` to this app, so you don't need CORS.

### `GET /api/health`
`{"status": "ok"}`

### `GET /api/users`
The seeded demo users for the dummy login picker.
```json
[{"user_id": "7c9e…uuid", "display_name": "Asha"}]
```

### `POST /api/bots/{bot_id}/chat`
Header: `X-User-Id: <uuid>`. Body:
```json
{"thread_id": "uuid made by the UI", "message": "Plan a 3-day budget trip to Goa"}
```
Response: `Content-Type: text/event-stream`. Each event is one line `data: <json>` followed by a blank line.

### `POST /api/bots/{bot_id}/resume`
Same header. Body:
```json
{"thread_id": "…", "interrupt_id": "…", "resume": {"action": "approve"}}
```
`resume` is one of:
- `{"action": "approve"}`
- `{"action": "reject", "feedback": "find something cheaper"}`
- `{"action": "submit", "values": {"food": "Vegetarian", "pace": "Relaxed", "avoid": ""}}`
- `{"action": "skip"}`

Response: the same event stream as `/chat`.

### `POST /api/bots/{bot_id}/admin/ingest` (optional, RAG bots only)
Header: `X-Admin-Key: <ADMIN_API_KEY>`. No body. Embeds documents that have no vector yet.
```json
{"status": "ok", "indexed": 5, "batches": 1}
```
`403` when the key is missing or wrong, or `ADMIN_API_KEY` is not set on the server. The UI shows the
Admin Ops panel only for bots with `adminOps: { supportsIngest: true }` in `app/src/config/bots.ts`.

### Events (the `data:` JSON)

| `type` | Other fields | UI shows |
|---|---|---|
| `token` | `text` | Appends text to the current assistant bubble |
| `tool` | `name`, `status` (`start` / `end`), optional `detail` | A "tool running / done" line |
| `interrupt` | `interrupt` (below) | A card; the chat box is locked until the user answers |
| `error` | `message` | A red error line |
| `done` | none | End of this turn |

**Approval interrupt:**
```json
{"id": "…", "kind": "approval", "title": "Book this trip?", "summary": "…",
 "details": [{"label": "Stay", "value": "Sea Breeze, ₹3000/night × 2"}],
 "total": "₹6,900 per person", "payload": {"place_id": "GOA", "stay_id": "…"}}
```

**Input interrupt:**
```json
{"id": "…", "kind": "input", "title": "Your travel preferences", "prompt": "…",
 "fields": [{"name": "food", "label": "Food", "type": "select", "options": ["Vegetarian", "Any"]},
            {"name": "avoid", "label": "Anything to avoid?", "type": "text", "placeholder": "…"}],
 "allow_skip": true}
```

## Rules the UI assumes

- `user_id` comes **only** from the `X-User-Id` header → your graph's config. Never from the LLM.
- `thread_id` is the LangGraph checkpointer thread. State must live in Postgres, not in memory,
  so `/resume` works on any container instance.
- On approve, book the **payload you sent in the interrupt**, not something the LLM regenerates.
- Always end a stream with `done` (or `error`), so the UI unlocks.

## Names to look up (not the solution)

- FastAPI: `APIRouter`, `app.include_router(router, prefix=...)`, `Header(...)`, `Depends`,
  `StreamingResponse(media_type="text/event-stream")` or the `sse-starlette` package's `EventSourceResponse`
- LangGraph: `graph.astream(..., stream_mode=["messages", "updates"])`, `interrupt()`, `Command(resume=...)`,
  `config={"configurable": {"thread_id": ..., "user_id": ...}}`, `AsyncPostgresSaver`
- Run: `uvicorn main:app --reload --port 8000`, then set `VITE_USE_MOCK=false` in `../app/.env.development`

## Schema changes

No migration tool (Alembic) is wired yet, so run these idempotent DDL statements in `psql` (both locally on port `5433` and on Azure Flexible Server before deploying R3/R4):

```sql
-- R3: durable per-thread user ownership across container restarts / replicas
CREATE TABLE IF NOT EXISTS thread_owners (
  thread_id  TEXT PRIMARY KEY,
  user_id    UUID NOT NULL REFERENCES users(user_id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- R4 / C3: verify no duplicate bookings exist first, then enforce DB-level idempotency
SELECT user_id, payload_hash, count(*) FROM bookings GROUP BY 1, 2 HAVING count(*) > 1;
CREATE UNIQUE INDEX IF NOT EXISTS ux_bookings_user_payload ON bookings (user_id, payload_hash);
```
