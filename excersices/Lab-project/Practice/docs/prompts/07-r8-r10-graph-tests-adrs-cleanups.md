# Prompt 7: End-to-end graph tests with a fake LLM (R8) + remaining cleanups and ADRs (R10)

> **When to run:** after 04 and 05 (the tests assert their behaviour). 06 is not required first.
> **Source:** enterprise review of 30 Nov 2026 (`TRIP_BUDDY_PLANNER_HANDOFF.md` §10, R8, R10). Senior bar: "tested: offline pytest with a fake LLM and fake embeddings".
> **Line numbers** were checked against `24ca949` on 1 Dec 2026. Re-read before editing.

```markdown
You are working in the repo `Scaler-AI-Infusion-Bootcamp`, project folder `excersices/Lab-project/Practice/` ("Trip Buddy").
Read `AGENTS.md` at the repo root first. Under AGENTS.md you MAY author/edit test files (`api/tests/**`) directly. For application code the learner grants
"edit it for me" ONLY for: `api/bots/trip_buddy/graph.py` (memory-note text, Part B.1) and `api/bots/trip_buddy/store.py` (Part B.2 if still needed).
Create ADR markdown files under `docs/adr/`. Never read/print/commit `.env`. Do NOT commit. Do NOT edit `eval_*.py`.

## Context
Graph (`api/bots/trip_buddy/graph.py`): `build_trip_graph(checkpointer, store, tools)` compiles
START -> load_memory -> (needs_clarification ? END : onboarding) -> planner <-> tools (ToolNode) -> approval -> (approve: book_trip -> END | reject: planner, max 3 | END).
- `load_memory` calls `_extract_trip_request` (LLM structured output) and `lookup_destination.invoke` (DB) and reads `store` (`("prefs", uid)`, `("memories", uid)`).
- `onboarding` interrupts with kind `input` when the user has no prefs, then writes prefs (`store.aput` + `save_user_prefs` DB).
- `planner` calls `get_llm(max_tokens=600).bind_tools(active_tools).ainvoke(...)`, then `build_plan_from_db` (DB).
- `approval` interrupts with kind `approval`; `book_trip` calls `save_booking` (DB) or A2A, then `store.aput` memory.
- `_filter_allowed_tools` only binds tools whose names are in `ALLOWED_TOOL_NAMES`, so fake tools must reuse the real names.
Existing tests: `api/tests/test_trip_buddy.py` (9 unit tests). Prompts 04/05 may have added `test_plan_and_citations.py` and `test_persistence_and_resume.py`; read them and do not duplicate.

## Part A (R8): new `api/tests/test_graph_e2e.py`, fully offline (no DB, no network, no LLM)

### Fakes (put shared ones in `api/tests/conftest.py`)
- `FakeToolCallingLLM`: subclass `langchain_core.language_models.fake_chat_models.GenericFakeChatModel` (or `BaseChatModel`) that takes a list of scripted `AIMessage`s,
  returns them in order from `_generate`/`_agenerate`, and overrides `bind_tools(self, tools, **kw)` to return `self`. Record every input message list for assertions.
  Script for a happy path: (1) `AIMessage(content="", tool_calls=[{"name":"search_stays","args":{"place_id":"GOA"},"id":"c1"}])`,
  (2) `AIMessage(content="", tool_calls=[{"name":"search_travel_tips_tool","args":{"query":"goa monsoon","place_id":"GOA"},"id":"c2"}])`,
  (3) `AIMessage(content="I recommend Palm Grove for ₹2,000/night. Avoid July swims [goa-monsoon-1] [goa-fake-9].")`.
- Fake tools with the REAL names (`langchain_core.tools.tool` decorated functions): `search_stays` returns two rows (Palm Grove id 1 ₹2000, Taj Exotica id 2 ₹6000);
  `search_travel_tips_tool` returns `[{"doc_id":"goa-monsoon-1","content":"..."}]`; `lookup_destination`, `get_weather`, `compute_trip_cost` simple stubs.
  Pass them via `build_trip_graph(tools=[...])`.
- `monkeypatch` in the `graph` module namespace (not the source module): `get_llm` -> returns the fake; `_extract_trip_request` -> async returning `TripRequest(destination="Goa", nights=2, people=2)`;
  `lookup_destination` -> object with `.invoke(...)` returning `{"found": True, "place_id": "GOA"}`; `_load_db_user_prefs` -> `(False, {})`; `save_user_prefs` -> records calls;
  `build_plan_from_db` -> fake that builds a plan dict with the same shape as `store.build_plan_from_db` using the stay chosen by `stay_id` (record kwargs);
  `save_booking` -> records calls and returns `"TB-TEST0001"`. Ensure `BOOKING_AGENT_URL` is unset (`monkeypatch.delenv(..., raising=False)`).
- Use `InMemorySaver()` and `InMemoryStore()` (no index) as checkpointer/store.
- Config: `{"configurable": {"thread_id": "t1", "user_id": str(uuid.uuid4())}, "recursion_limit": 20}`.

### Tests
1. `test_happy_path_onboarding_plan_approve_book`: `ainvoke({"message": "..."})` -> stops at onboarding interrupt (read `graph.aget_state(config).tasks[0].interrupts[0].value["kind"] == "input"`);
   resume `Command(resume={"action":"skip"})` -> stops at approval interrupt; assert the approval payload's `stay_name == "Palm Grove"` (R1 regression) and `build_plan_from_db` got `stay_id=1`;
   resume `{"action":"approve"}` -> final state `reply` contains `"TB-TEST0001"`; `save_booking` called exactly once with the approved payload; one memory written under `("memories", user_id)`.
2. `test_citations_sanitised_in_state`: in the final state, `reply` keeps `[goa-monsoon-1]` and drops `[goa-fake-9]`.
3. `test_user_id_never_from_llm`: script a tool call whose args include `"user_id": "attacker"`; assert `save_booking` received the config's user id (it is the only source).
4. `test_reject_then_cheaper_replan`: reject once -> planner runs again, `build_plan_from_db` receives `max_room_price` lower than the previous `room_price`; after `MAX_REPLANS` rejects the graph ends with the max-replan reply and no booking.
5. `test_resume_after_restart`: run to the approval interrupt with graph A built on checkpointer `cp`; build a NEW graph B with the same `cp` (simulates a process restart with a durable checkpointer); resume approve on B -> booking happens once. Also assert no side effect ran twice (save_user_prefs called once across both graphs: this checks the "no writes above interrupt()" invariant).
6. `test_unknown_destination_ends_with_clarification`: `lookup_destination` returns `{"found": False, "supported_places": ["GOA","COORG"]}` -> graph ends, reply lists supported places, no planner LLM call.
7. `test_existing_prefs_skip_onboarding`: `_load_db_user_prefs` -> `(True, {...})` -> first interrupt is `approval`, not `input`.

### Router / HTTP tests: add to `api/tests/test_router_http.py`
Use `TestClient` with a small FastAPI app including the trip_buddy router.
- `/chat` with no `X-User-Id` -> 401; malformed UUID -> 401 (override `get_db` with a generator yielding a fake session whose `get` returns None, so no real DB is touched).
- SSE contract: with the fake graph from Part A on `app.state.trip_graph` and `get_current_user` overridden, POST `/chat` and parse `data:` lines; assert the event types appear in a valid order, that every `token` text joined does NOT contain `[goa-fake-9]` (R2 regression), and that the stream ends with `done` or an `interrupt`.

### MCP contract test: `api/tests/test_mcp_contract.py`
- Import `api/mcp_tools/server.py`'s `mcp` object; list its tools (use the FastMCP API available in the installed version, e.g. `await mcp.list_tools()`) and assert the set of names equals `graph.ALLOWED_TOOL_NAMES` and that each tool's input schema has the same parameter names as the matching LangChain tool in `tools.TOOLS` (`tool.args`). This catches drift between the two tool surfaces.

## Part B (R10 cleanups)
1. `graph.py:424` says "memory sync will retry later" but nothing retries. Change the text to an honest message ("Booking confirmed. I couldn't save it to your trip memory this time.") — do NOT build a retry/outbox now; record the outbox idea in ADR 006 instead.
2. If prompt 04 did not already remove the `"GOA"` fallback in `store.find_place_in_message` (`store.py:57-64`), do it now as described there.
3. Check `planner` handles `build_plan_from_db` returning/raising for a place with no cost row (should already raise after prompt 04) and add a test.

## Part C: ADRs (`docs/adr/`, Michael Nygard format: Title, Status, Context, Decision, Consequences, Alternatives considered; ≤ 1 page each)
Read `TRIP_BUDDY_DESIGN_SUMMARY.md` and `TRIP_BUDDY_PLANNER_HANDOFF.md` first and write ONLY what the code actually does (quote file paths):
- `001-langgraph-interrupt-for-human-approval.md` (interrupt/resume vs custom state machine; no writes above interrupt).
- `002-postgres-checkpointer-and-store.md` (AsyncPostgresSaver + AsyncPostgresStore on one pool vs Redis/Cosmos; scale-to-zero implication).
- `003-hybrid-rrf-retrieval-in-pgvector.md` (cosine + FTS with RRF vs vector-only vs Azure AI Search; cost at this scale).
- `004-deterministic-money-maths.md` (single `trip_cost` function; LLM picks, code validates).
- `005-a2a-booking-agent-and-idempotency.md` (shared secret now / Managed Identity later; `payload_hash` idempotency + UNIQUE index; shared DB trade-off).
- `006-mcp-tool-server-and-allow-list.md` (MCP stdio locally / streamable HTTP on ACA; allow-list in graph; bearer key; episodic-memory outbox deferred).
Add `docs/adr/README.md` as an index. Mark statuses honestly ("Accepted", or "Proposed" when the code is not merged yet).

## Verify
1. `cd api && DATABASE_URL=postgresql+psycopg://u:p@localhost:5433/x pytest -q tests/` -> all pass; paste the summary line and the count of tests before vs after.
2. Make each new test fail once on purpose (e.g. temporarily revert the R1 stay pick in your head and explain which assertion would fail) — state which test guards which review finding (R1, R2, R3, R4, R9).
3. `pytest -q --durations=5` and confirm the whole suite stays under ~10 s (offline).

## Deliverable
A table: test name -> what it verifies -> which finding/invariant it guards. Files changed. Evidence Ledger (*Ran & Passed* / *Read statically* / *Untested*).
```
