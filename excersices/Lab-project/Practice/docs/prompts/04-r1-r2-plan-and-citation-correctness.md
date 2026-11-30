# Prompt 4: Plan correctness (R1) + streamed citation guardrail (R2) + single cost formula (R10a)

> **When to run:** first of the quality-fix track (prompts 04–08). No other prompt depends on it, but 07 (tests) assumes it is done.
> **Source:** enterprise review of 30 Nov 2026, logged in `TRIP_BUDDY_PLANNER_HANDOFF.md` §10 (findings R1, R2, R10).
> **Line numbers** were checked against `24ca949` on 1 Dec 2026. Re-read the files before editing; if a line has moved, find it by content.

Copy everything inside the fence into Gemini.

```markdown
You are working in the repo `Scaler-AI-Infusion-Bootcamp`, project folder `excersices/Lab-project/Practice/` ("Trip Buddy").
Read `AGENTS.md` at the repo root first and follow it, with ONE explicit exception granted by the learner for this task:
**the learner says "edit it for me" for these files only:** `api/bots/trip_buddy/store.py`, `api/bots/trip_buddy/tools.py`,
`api/bots/trip_buddy/graph.py`, `api/bots/trip_buddy/router.py`, `api/booking_agent/main.py`, `api/mcp_tools/server.py`.
Do NOT edit any `eval_*.py` file. Do NOT read, print or commit `.env` (check key names only with `grep -o '^[A-Z_]*=' .env`).
Do NOT commit; leave changes in the working tree for review.

## Context you need (stack)
FastAPI + SSE, LangGraph `StateGraph` (nodes: load_memory -> onboarding -> planner <-> tools (ToolNode ReAct loop) -> approval (interrupt) -> book_trip),
`AsyncPostgresSaver` checkpointer, SQLAlchemy 2.0 sync sessions (`core.users.SessionLocal`) called through `asyncio.to_thread`,
`ChatAnthropic` via Azure AI Foundry (`core.llminfo.get_llm`). Tools live in `api/bots/trip_buddy/tools.py` and are also re-exposed
by the MCP server `api/mcp_tools/server.py` (which calls `tb_tools.<tool>.func(...)`). When `USE_MCP=true` the graph uses MCP tools
loaded by `langchain-mcp-adapters`, so ToolMessage content may be a JSON string OR a list of content blocks (`[{"type":"text","text":"<json>"}]`).

Architecture invariants you must keep (from AGENTS.md):
- `user_id` comes only from `RunnableConfig["configurable"]["user_id"]`, never from the LLM.
- No side-effecting writes above an `interrupt()` in a node.
- Money maths is plain Python, never LLM output.
- SSE event contract used by the React UI must not change: `{"type":"token","text"}`, `{"type":"tool","name","status"}`, `{"type":"interrupt","interrupt"}`, `{"type":"done"}`, `{"type":"error","message"}`.

## Problem R1 (High): the approval card books a different stay than the LLM recommended
Read first: `store.py:66-129` (`build_plan_from_db`), `graph.py:267-331` (`planner`), `graph.py:334-357` (`approval`), `tools.py:134-177`, `booking_agent/main.py:113-134`.
- `store.py:76-81` sorts stays `desc()` by default, so the first card always shows the MOST expensive stay, whatever the LLM wrote.
- After any reject, `cheaper=True` sorts `asc()`, so re-plan 2 and 3 produce the identical cheapest card (no progress).
- `state["max_budget"]` (from `TripRequest.max_budget_per_person`) is never used for the card.
- `graph.py:320-326` never tells `build_plan_from_db` which stay the LLM chose from its `search_stays` tool results.
- `store.py:73` silently falls back to `"GOA"` for an unknown place; `store.py:81` returns `None` when there are no stays and line 84 then crashes with AttributeError.
- The cost formula is duplicated in `store.py:83-86` and `tools.py:163-168` (`compute_trip_cost`). The booking agent re-verifies the price with `compute_trip_cost.func` (`booking_agent/main.py:120`); if the two copies ever drift, every A2A booking fails with 409.

### Required changes for R1
1. `store.py`: add a pure function `trip_cost(travel_cost_per_person: int, room_price_per_night: int, daily_spend_per_person: int, people: int, nights: int) -> dict[str, int]`
   that holds the ONLY copy of the formula (rooms = ceil(people/2); stay_share = (rooms*price*nights)//people; food_total = daily*nights;
   total_per_person = travel + stay_share + food_total; group_total = total*people). Raise `ValueError` if people < 1 or nights < 1.
   Return the same keys `compute_trip_cost` returns today (`rooms, nights, people, stay_share_per_person, food_total_per_person, total_per_person, group_total`).
2. `tools.py`: `compute_trip_cost` keeps its `@tool` decorator, signature and docstring (the LLM schema must not change) and its body becomes `return trip_cost(...)`.
   Import `trip_cost` from `bots.trip_buddy.store` (tools.py already imports from store, so there is no circular import).
3. `booking_agent/main.py:120`: call `trip_cost(...)` from store instead of `compute_trip_cost.func(...)`; drop the now-unused tools import.
4. `store.py` `build_plan_from_db`: new signature
   `build_plan_from_db(place_id: str, nights: int = 2, people: int = 2, stay_id: int | None = None, max_room_price: int | None = None) -> dict[str, Any]`
   (remove the `cheaper` parameter).
   - `place = db.get(Place, place_id)`, `cost = db.get(Cost, place_id)`; if either is None raise `ValueError(f"No place/cost row for {place_id}")`. No GOA fallback.
   - Query stays for the place, filtered `room_price_per_night <= max_room_price` when given, ordered **ascending** by price.
   - If the list is empty raise `ValueError("No stays under the price cap")`.
   - `stay = next((s for s in stays if s.stay_id == stay_id), stays[0])`. The LLM's pick is used only if it is a real stay of THIS place under the cap (validated, never trusted).
   - Use `trip_cost(...)` for rooms/food_total/per_person. Keep the payload keys, `payload_hash`, interrupt dict shape and return dict shape exactly as today (UI and booking agent depend on them).
   - Add one extra detail row ONLY when a budget is known: add a `max_budget: int | None = None` parameter; if `max_budget` and `per_person > max_budget` append
     `{"label": "Budget", "value": f"Over your ₹{max_budget:,} budget by ₹{per_person - max_budget:,}"}`. The payload must NOT include max_budget (hash stability).
5. `graph.py`: add a module-level helper `_pick_recommended_stay(reply: str, messages: list[AnyMessage]) -> int | None`.
   - Walk messages newest-first; for each `ToolMessage` with `name == "search_stays"`, parse its content: if `str` -> `json.loads`;
     if `list` -> join the `text` of `{"type":"text"}` blocks (and plain strings) then `json.loads`; ignore parse errors.
   - Accept either a JSON list of rows or a dict wrapper (`{"result": [...]}`) if that is what the MCP adapter yields; check by running the MCP path once (see Verify).
   - Return the `stay_id` of the first row whose non-empty `stay_name` appears case-insensitively in `reply`. If two names match, prefer the longest name (avoids "Taj" matching inside "Taj Exotica").
   - Pure function, no I/O, no LLM call.
   Put the content-normalising code in a small helper `_tool_payload(msg: ToolMessage) -> Any` and reuse it in `_collect_retrieved_doc_ids` (`graph.py:144-156`)
   so citations also work when MCP returns content blocks (that is the suspected second half of R2).
6. `graph.py` `planner` (lines 318-331): replace the `build_plan_from_db` call:
   - `prev_price = (state.get("plan") or {}).get("room_price") if cheaper else None`
   - call with `place_id, nights, people, stay_id=_pick_recommended_stay(clean_reply, all_msgs), max_room_price=(prev_price - 1) if prev_price else None, max_budget=state.get("max_budget")`
   - `except ValueError:` when `cheaper` is True, return `{"messages": new_msgs, "reply": "That is already the cheapest stay I have for this destination.", "plan": state.get("plan")}`
     and make the graph END instead of re-showing the same card: add a `no_cheaper_option: bool` key to `TripState`, set it True here, and in
     `route_after_planner` return `"__end__"` when it is set (update its `Literal` type). Reset it to False in `load_memory`'s `base_update`.
     When `cheaper` is False, re-raise (a missing place/cost row is a data bug and must surface as the router's generic error with a ref id).
7. Update the system prompt rule list in `planner` with one more rule: "6. In the final recommendation, name exactly one stay using the exact stay_name returned by search_stays."
   (This makes the deterministic match reliable; do not ask the LLM for an id.)
8. `store.py:57-64` `find_place_in_message` also returns `"GOA"` as a fallback. `grep -rn find_place_in_message api/`; if nothing calls it, delete it; otherwise return `None` and handle it at the caller.

## Problem R2 (High): the citation guardrail never reaches the user
Read first: `router.py:61-141` (`_stream_graph`), `graph.py:144-167`.
- `router.py:80-88` streams raw planner tokens straight to the browser.
- `router.py:122-127` sends the sanitised `reply` only for nodes OTHER than `planner`. So `_sanitize_citations` only cleans checkpoint state; users still see made-up `[doc_id]` tags.

### Required changes for R2 (router.py only, plus the shared helper above)
1. Add `class _CitationFilter` in `router.py` (after `_chunk_text`):
   - `__init__(self, allowed: set[str])`, attribute `allowed` (mutable set), private buffer `_buf: str`.
   - `feed(text: str) -> str`: character loop. Outside a tag, pass characters through. On `[` start buffering. While buffering, append; when `]` arrives OR the buffer exceeds 64 chars, resolve it.
   - resolve: if the whole buffer fully matches `\[([a-z0-9]+-[a-z0-9-]+)\]` (same regex as `graph.py:166`) and group 1 is NOT in `allowed`, drop it (return `""`); otherwise return the buffer unchanged (normal brackets like `[optional]` or markdown links still show).
   - `flush() -> str`: return and clear whatever is buffered (called once before `done`).
   - Keeps true token streaming: only text inside a candidate tag is delayed, at most 64 chars.
2. In `_stream_graph`, before `graph.astream(...)`:
   `snapshot = await graph.aget_state(config)` and seed `allowed = _collect_retrieved_doc_ids(list((snapshot.values or {}).get("messages") or []))`
   (needed because a cheaper re-plan legitimately re-cites tips retrieved in an earlier turn). Import `_collect_retrieved_doc_ids` from `bots.trip_buddy.graph`.
3. Planner tokens: `delta = cite.feed(_chunk_text(msg_chunk.content))`, yield only if non-empty.
4. In the `node_name == "tools"` branch, BEFORE emitting the tool events: `cite.allowed |= _collect_retrieved_doc_ids(node_output.get("messages") or [])`.
5. Before `yield sse({"type": "done"})`: `if tail := cite.flush(): yield sse({"type": "token", "text": tail})`.
6. Optional cleanup while there: whitespace left after a dropped tag (`"swim  ."`) is acceptable; do NOT collapse whitespace in the stream (it would corrupt markdown newlines).

## Tests (you MAY write tests; AGENTS.md allows agents to author `api/tests/**`)
Add to `api/tests/test_trip_buddy.py` (or a new `api/tests/test_plan_and_citations.py`), all offline, no DB, no LLM:
- `test_trip_cost_single_formula`: `trip_cost(1200, 2000, 800, 5, 2)` equals `compute_trip_cost.func(...)` with the same args; `ValueError` for people=0.
- `test_pick_recommended_stay_matches_reply`: two `ToolMessage(name="search_stays", tool_call_id="t1", content=json.dumps([...]))` rows "Palm Grove" (id 1, ₹2000) and "Taj Exotica" (id 2, ₹6000); reply "I recommend Palm Grove" -> 1; reply with no name -> None; content given as a list of `{"type":"text","text": json}` blocks -> still 1.
- `test_pick_recommended_stay_prefers_longest_name`: rows "Taj" and "Taj Exotica", reply mentions "Taj Exotica" -> Taj Exotica's id.
- `test_citation_filter_streaming`: `_CitationFilter({"goa-season"})`, feed `"swim [goa-se"` then `"ason] not [goa-fake-9]."` then flush -> concatenated `"swim [goa-season] not ."`.
- `test_citation_filter_keeps_normal_brackets`: `"[optional] and [x]"` passes unchanged; an unterminated `"[goa-"` comes back on `flush()`.
- `test_collect_doc_ids_from_content_blocks`: ToolMessage with list-of-blocks content yields the doc ids.
- `build_plan_from_db` needs a DB: write `test_build_plan_from_db_validates_stay_and_cap` with `monkeypatch` replacing `store.SessionLocal` by a fake context manager whose `get()` and `scalars().all()` return `SimpleNamespace` rows. Assert: unknown `stay_id` -> cheapest; valid `stay_id` -> that stay; `max_room_price` below every stay -> `ValueError`; missing place -> `ValueError`; budget row appears only when over budget; payload has no `max_budget` key.
Existing tests must still pass.

## Verify (run, don't just read)
From `excersices/Lab-project/Practice`:
1. `python3.12 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt` (skip if `.venv` already works).
2. `cd api && DATABASE_URL=postgresql+psycopg://u:p@localhost:5433/x pytest -q tests/` (the dummy URL is enough: the engine connects lazily).
3. `python -m compileall -q api` and `grep -rn "compute_trip_cost.func\|cheaper=" api/` (no stale callers of the removed parameter; the MCP server may still call `compute_trip_cost.func`, which is fine).
4. If Postgres (port 5433) and Azure keys are available: start the API (`uvicorn main:app --port 8000` from `api/`), chat "2 nights in Goa for 2 people, cheapest stay", and confirm the card's Stay row equals the stay named in the streamed text; reject twice and confirm each card is cheaper or the "already the cheapest" message ends the turn. Repeat once with `USE_MCP=true` and confirm real `[doc_id]` citations survive (this checks the content-block shape).

## Deliverable
- List every file changed with a one-line reason.
- Paste `pytest` output.
- End with an **Evidence Ledger**: *Ran & Passed* / *Read statically* / *Untested* (be honest: live LLM/DB steps are Untested unless you actually ran them).
- Then 2 senior interview questions about this change (e.g. "why validate the LLM's stay choice instead of asking it for a stay_id?").
```
