import asyncio
from types import SimpleNamespace
from typing import Any
import uuid

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command
import pytest

from bots.trip_buddy import graph as tb_graph
from bots.trip_buddy.tools import TripRequest
from tests.conftest import FakeToolCallingLLM, make_fake_trip_tools


def _patch_graph_dependencies(
    monkeypatch: pytest.MonkeyPatch,
    llm: FakeToolCallingLLM,
    *,
    has_prefs: bool = False,
    place_found: bool = True,
) -> dict[str, list[Any]]:
    records: dict[str, list[Any]] = {"prefs": [], "plans": [], "bookings": []}
    stays = [
        {"stay_id": 1, "stay_name": "Palm Grove", "room_price": 2000},
        {"stay_id": 2, "stay_name": "Taj Exotica", "room_price": 6000},
    ]

    async def fake_extract(_msg: str) -> TripRequest:
        return TripRequest(destination="Goa", nights=2, people=2)

    def fake_lookup(_args: dict[str, Any]) -> dict[str, Any]:
        if not place_found:
            return {"found": False, "supported_places": ["GOA", "COORG"]}
        return {"found": True, "place_id": "GOA"}

    def fake_build_plan(
        place_id: str,
        nights: int = 2,
        people: int = 2,
        stay_id: int | None = None,
        max_room_price: int | None = None,
        max_budget: int | None = None,
    ) -> dict[str, Any]:
        records["plans"].append(
            {"place_id": place_id, "stay_id": stay_id, "max_room_price": max_room_price, "max_budget": max_budget}
        )
        candidates = [
            s for s in stays if max_room_price is None or s["room_price"] <= max_room_price
        ]
        if not candidates:
            raise ValueError("No stays under the price cap")
        chosen = next((s for s in candidates if s["stay_id"] == stay_id), candidates[0])
        payload = {
            "place_id": place_id,
            "stay_id": chosen["stay_id"],
            "stay_name": chosen["stay_name"],
            "nights": nights,
            "people": people,
            "total_per_person": 1200 + chosen["room_price"] + 1600,
            "payload_hash": f"hash-{chosen['stay_id']}",
        }
        return {
            "place_name": "Goa",
            "best_months": "Nov-Feb",
            "stay_name": chosen["stay_name"],
            "room_price": chosen["room_price"],
            "interrupt": {
                "id": f"int-{chosen['stay_id']}",
                "kind": "approval",
                "title": "Book this Goa trip",
                "details": [],
                "total": f"₹{payload['total_per_person']:,}",
                "payload": payload,
            },
        }

    def fake_save_prefs(user_id: uuid.UUID, prefs: dict[str, Any]) -> None:
        records["prefs"].append((user_id, prefs))

    def fake_save_booking(user_id: uuid.UUID, payload: dict[str, Any]) -> str:
        records["bookings"].append((user_id, payload))
        return "TB-TEST0001"

    monkeypatch.delenv("BOOKING_AGENT_URL", raising=False)
    monkeypatch.setattr(tb_graph, "get_llm", lambda **kw: llm)
    monkeypatch.setattr(tb_graph, "_extract_trip_request", fake_extract)
    monkeypatch.setattr(tb_graph, "lookup_destination", SimpleNamespace(invoke=fake_lookup))
    monkeypatch.setattr(
        tb_graph,
        "_load_db_user_prefs",
        lambda _uid: (has_prefs, {"food": "Vegetarian"} if has_prefs else {}),
    )
    monkeypatch.setattr(tb_graph, "save_user_prefs", fake_save_prefs)
    monkeypatch.setattr(tb_graph, "build_plan_from_db", fake_build_plan)
    monkeypatch.setattr(tb_graph, "save_booking", fake_save_booking)
    return records


def _happy_llm() -> FakeToolCallingLLM:
    return FakeToolCallingLLM(
        responses=[
            AIMessage(content="", tool_calls=[{"name": "search_stays", "args": {"place_id": "GOA"}, "id": "c1"}]),
            AIMessage(
                content="",
                tool_calls=[{"name": "search_travel_tips_tool", "args": {"query": "goa monsoon", "place_id": "GOA"}, "id": "c2"}],
            ),
            AIMessage(content="I recommend Palm Grove for ₹2,000/night. Avoid July swims [goa-monsoon-1] [goa-fake-9]."),
        ]
    )


def test_happy_path_onboarding_plan_approve_book_and_citations(monkeypatch: pytest.MonkeyPatch) -> None:
    """R1/R2/R8: End-to-end onboarding -> tool calls -> R1 stay match -> R2 state citation sanitization -> booking + memory."""
    llm = _happy_llm()
    records = _patch_graph_dependencies(monkeypatch, llm, has_prefs=False)
    store = InMemoryStore()
    graph = tb_graph.build_trip_graph(
        checkpointer=InMemorySaver(),
        store=store,
        tools=make_fake_trip_tools(),
    )
    uid = uuid.uuid4()
    cfg = {"configurable": {"thread_id": "thr-e2e-1", "user_id": str(uid)}, "recursion_limit": 20}

    async def _run() -> dict[str, Any]:
        await graph.ainvoke({"message": "Plan a Goa trip"}, cfg)
        snap1 = await graph.aget_state(cfg)
        assert snap1.tasks[0].interrupts[0].value["kind"] == "input"

        await graph.ainvoke(Command(resume={"action": "skip"}), cfg)
        snap2 = await graph.aget_state(cfg)
        approval_val = snap2.tasks[0].interrupts[0].value
        assert approval_val["kind"] == "approval"
        assert approval_val["payload"]["stay_name"] == "Palm Grove"
        assert "[goa-monsoon-1]" in snap2.values["reply"]
        assert "[goa-fake-9]" not in snap2.values["reply"]

        return await graph.ainvoke(Command(resume={"action": "approve"}), cfg)

    final_state = asyncio.run(_run())
    assert records["plans"][-1]["stay_id"] == 1
    assert "TB-TEST0001" in final_state["reply"]
    assert len(records["bookings"]) == 1
    memories = store.search(("memories", str(uid)))
    assert len(memories) == 1


def test_citations_sanitised_in_planner_state(monkeypatch: pytest.MonkeyPatch) -> None:
    """R2/R8: Verify planner state reply keeps [goa-monsoon-1] and drops hallucinated [goa-fake-9]."""
    llm = _happy_llm()
    _patch_graph_dependencies(monkeypatch, llm, has_prefs=True)
    graph = tb_graph.build_trip_graph(
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        tools=make_fake_trip_tools(),
    )
    cfg = {"configurable": {"thread_id": "thr-cite", "user_id": str(uuid.uuid4())}, "recursion_limit": 20}

    async def _run() -> dict[str, Any]:
        await graph.ainvoke({"message": "Plan Goa"}, cfg)
        return dict((await graph.aget_state(cfg)).values)

    vals = asyncio.run(_run())
    assert "[goa-monsoon-1]" in vals["reply"]
    assert "[goa-fake-9]" not in vals["reply"]


def test_user_id_never_from_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    """Invariant: Booking always receives user_id from RunnableConfig even if an LLM tool_call injects attacker id."""
    llm = FakeToolCallingLLM(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "search_stays",
                        "args": {"place_id": "GOA", "user_id": "attacker-uuid"},
                        "id": "c1",
                    }
                ],
            ),
            AIMessage(content="I recommend Palm Grove."),
        ]
    )
    records = _patch_graph_dependencies(monkeypatch, llm, has_prefs=True)
    graph = tb_graph.build_trip_graph(
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        tools=make_fake_trip_tools(),
    )
    real_uid = uuid.uuid4()
    cfg = {"configurable": {"thread_id": "thr-uid", "user_id": str(real_uid)}, "recursion_limit": 20}

    async def _run() -> None:
        await graph.ainvoke({"message": "Plan Goa"}, cfg)
        await graph.ainvoke(Command(resume={"action": "approve"}), cfg)

    asyncio.run(_run())
    assert len(records["bookings"]) == 1
    assert records["bookings"][0][0] == real_uid


def test_reject_then_cheaper_replan_and_no_cheaper_end(monkeypatch: pytest.MonkeyPatch) -> None:
    """R1: Re-plan narrows max_room_price below prior stay; when none remain cheaper, ends gracefully."""
    llm = FakeToolCallingLLM(
        responses=[
            AIMessage(content="", tool_calls=[{"name": "search_stays", "args": {"place_id": "GOA"}, "id": "c1"}]),
            AIMessage(content="I recommend Taj Exotica."),
            AIMessage(content="I recommend Palm Grove."),
            AIMessage(content="I recommend Palm Grove."),
        ]
    )
    records = _patch_graph_dependencies(monkeypatch, llm, has_prefs=True)
    graph = tb_graph.build_trip_graph(
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        tools=make_fake_trip_tools(),
    )
    cfg = {"configurable": {"thread_id": "thr-replan", "user_id": str(uuid.uuid4())}, "recursion_limit": 20}

    async def _run() -> dict[str, Any]:
        await graph.ainvoke({"message": "Plan Goa"}, cfg)
        assert records["plans"][0]["stay_id"] == 2
        await graph.ainvoke(Command(resume={"action": "reject", "feedback": "cheaper"}), cfg)
        assert records["plans"][1]["max_room_price"] == 5999
        return await graph.ainvoke(Command(resume={"action": "reject", "feedback": "even cheaper"}), cfg)

    final_state = asyncio.run(_run())
    assert final_state["no_cheaper_option"] is True
    assert "already the cheapest stay" in final_state["reply"]
    assert len(llm.seen_messages) >= 3
    sys_contents = {msgs[0].content for msgs in llm.seen_messages}
    assert len(sys_contents) == 1
    assert sys_contents == {tb_graph.PLANNER_SYSTEM_PROMPT}
    replan_human_msg = llm.seen_messages[2][-1]
    assert "cheaper_replan=True" in str(replan_human_msg.content)
    assert "cheaper" in str(replan_human_msg.content)


def test_resume_after_restart_preserves_state_and_single_side_effect(monkeypatch: pytest.MonkeyPatch) -> None:
    """R8 / Phase 2 invariant: Rebuild a fresh graph on the same checkpointer mid-approval; side effects run once."""
    llm = _happy_llm()
    records = _patch_graph_dependencies(monkeypatch, llm, has_prefs=False)
    cp = InMemorySaver()
    st = InMemoryStore()
    tools = make_fake_trip_tools()
    graph_a = tb_graph.build_trip_graph(checkpointer=cp, store=st, tools=tools)
    graph_b = tb_graph.build_trip_graph(checkpointer=cp, store=st, tools=tools)
    cfg = {"configurable": {"thread_id": "thr-restart", "user_id": str(uuid.uuid4())}, "recursion_limit": 20}

    async def _run() -> dict[str, Any]:
        await graph_a.ainvoke({"message": "Plan Goa"}, cfg)
        await graph_a.ainvoke(Command(resume={"action": "skip"}), cfg)
        return await graph_b.ainvoke(Command(resume={"action": "approve"}), cfg)

    out = asyncio.run(_run())
    assert "TB-TEST0001" in out["reply"]
    assert len(records["prefs"]) == 1
    assert len(records["bookings"]) == 1


def test_unknown_destination_ends_with_clarification(monkeypatch: pytest.MonkeyPatch) -> None:
    """C4/R8: Unknown destination terminates cleanly after load_memory without calling planner LLM."""
    llm = _happy_llm()
    _patch_graph_dependencies(monkeypatch, llm, has_prefs=True, place_found=False)
    graph = tb_graph.build_trip_graph(
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        tools=make_fake_trip_tools(),
    )
    cfg = {"configurable": {"thread_id": "thr-unknown", "user_id": str(uuid.uuid4())}, "recursion_limit": 20}

    out = asyncio.run(graph.ainvoke({"message": "Plan Mars"}, cfg))
    assert "Supported destinations: GOA, COORG" in out["reply"]
    assert llm.seen_messages == []


def test_existing_prefs_skip_onboarding(monkeypatch: pytest.MonkeyPatch) -> None:
    """R8: Users with saved preferences jump straight to approval interrupt without onboarding prompt."""
    llm = _happy_llm()
    _patch_graph_dependencies(monkeypatch, llm, has_prefs=True)
    graph = tb_graph.build_trip_graph(
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        tools=make_fake_trip_tools(),
    )
    cfg = {"configurable": {"thread_id": "thr-has-prefs", "user_id": str(uuid.uuid4())}, "recursion_limit": 20}

    async def _run() -> str:
        await graph.ainvoke({"message": "Plan Goa"}, cfg)
        snap = await graph.aget_state(cfg)
        return snap.tasks[0].interrupts[0].value["kind"]

    assert asyncio.run(_run()) == "approval"


def test_greeting_fast_path_introduces_trip_buddy_without_llm_or_extractor(monkeypatch: pytest.MonkeyPatch) -> None:
    """Short greetings like 'Hi' short-circuit before store.asearch and LLM extractor with Trip Buddy intro."""
    llm = _happy_llm()
    _patch_graph_dependencies(monkeypatch, llm, has_prefs=False, place_found=False)

    async def fail_if_called(_msg: str) -> TripRequest:
        raise AssertionError("_extract_trip_request should not be called for trivial greetings")

    monkeypatch.setattr(tb_graph, "_extract_trip_request", fail_if_called)

    graph = tb_graph.build_trip_graph(
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        tools=make_fake_trip_tools(),
    )
    cfg = {"configurable": {"thread_id": "thr-hi", "user_id": str(uuid.uuid4())}, "recursion_limit": 20}

    out = asyncio.run(graph.ainvoke({"message": "Hi"}, cfg))
    assert out["needs_clarification"] is True
    assert "Trip Buddy" in out["reply"]
    assert "Supported destinations:** GOA, COORG" in out["reply"]
    assert llm.seen_messages == []


def test_help_intent_from_extractor_introduces_trip_buddy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Natural capability questions classified as greeting_or_help return the Trip Buddy intro without calling planner."""
    llm = _happy_llm()
    _patch_graph_dependencies(monkeypatch, llm, has_prefs=True, place_found=False)

    async def help_intent_extract(_msg: str) -> TripRequest:
        return TripRequest(intent="greeting_or_help", destination=None)

    monkeypatch.setattr(tb_graph, "_extract_trip_request", help_intent_extract)

    graph = tb_graph.build_trip_graph(
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        tools=make_fake_trip_tools(),
    )
    cfg = {"configurable": {"thread_id": "thr-help-intent", "user_id": str(uuid.uuid4())}, "recursion_limit": 20}

    out = asyncio.run(graph.ainvoke({"message": "what kind of assistant are you?"}, cfg))
    assert out["needs_clarification"] is True
    assert "Trip Buddy" in out["reply"]
    assert "Supported destinations:** GOA, COORG" in out["reply"]
    assert llm.seen_messages == []


def test_downstream_warmup_pings_booking_and_mcp_and_debounces(monkeypatch: pytest.MonkeyPatch) -> None:
    """Warm-up helper skips when URLs are unset, pings booking-agent + mcp-tools together, and debounces."""
    monkeypatch.setattr(tb_graph, "_LAST_DOWNSTREAM_WARMUP_AT", 0.0)
    monkeypatch.delenv("BOOKING_AGENT_URL", raising=False)
    monkeypatch.delenv("MCP_SERVER_URL", raising=False)
    assert tb_graph.trigger_downstream_warmup() is False

    calls: list[list[str]] = []

    async def fake_ping(urls: list[str]) -> None:
        calls.append(urls)

    monkeypatch.setenv("BOOKING_AGENT_URL", "https://booking-agent.internal.test/")
    monkeypatch.setenv("MCP_SERVER_URL", "https://mcp-tools.internal.test/mcp")
    monkeypatch.setattr(tb_graph, "_ping_downstream_health", fake_ping)

    async def _run() -> tuple[bool, bool]:
        first = tb_graph.trigger_downstream_warmup(min_interval_sec=60.0)
        await asyncio.gather(*list(tb_graph._WARMUP_TASKS))
        second = tb_graph.trigger_downstream_warmup(min_interval_sec=60.0)
        return first, second

    first, second = asyncio.run(_run())
    assert first is True
    assert second is False
    assert calls == [
        [
            "https://booking-agent.internal.test/health",
            "https://mcp-tools.internal.test/healthz",
        ]
    ]
