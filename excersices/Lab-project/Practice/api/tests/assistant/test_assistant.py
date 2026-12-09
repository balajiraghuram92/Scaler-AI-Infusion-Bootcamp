"""Offline tests for assistant supervisor: 12-message routing table, clarify, memory isolation, interrupt passthrough."""

import asyncio
import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from bots.assistant.graph import build_assistant_graph
from bots.assistant.router import router as assistant_router
from core.users import User, get_current_user
from tests.assistant.fakes import ScriptedAssistantLLM


def _parse_sse(text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for block in text.split("\n\n"):
        for line in block.splitlines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:].strip()))
    return events


def _stub_subgraph(label: str):
    from typing import TypedDict
    from langgraph.graph import END, START, StateGraph

    class StubState(TypedDict, total=False):
        message: str
        reply: str

    b = StateGraph(StubState)
    b.add_node("run", lambda s: {"reply": f"{label}:{s.get('message', '')}"})
    b.add_edge(START, "run")
    b.add_edge("run", END)
    return b.compile()


ROUTING_TABLE = [
    ("Plan a 3-day trip to Goa", "trip-buddy", "trip_buddy:"),
    ("Find a budget hotel in Coorg", "trip-buddy", "trip_buddy:"),
    ("Check weather for my upcoming trip", "trip-buddy", "trip_buddy:"),
    ("Why did NPS drop this quarter?", "nps-analyst", "nps_analyst:"),
    ("Show top detractor themes", "nps-analyst", "nps_analyst:"),
    ("Which product has highest revenue at risk?", "nps-analyst", "nps_analyst:"),
    ("What is the store return policy?", "doc-rag", "doc_rag:"),
    ("How long does shipping take?", "doc-rag", "doc_rag:"),
    ("What does the warranty cover?", "doc-rag", "doc_rag:"),
    ("Evaluate LDG at 2.5%", "investment-committee", "investment_committee:"),
    ("Should we buy NGP for 2%?", "investment-committee", "investment_committee:"),
    ("Something unclear happened", "", "clarify"),
]


@pytest.mark.parametrize(("message", "expected_bot", "expected_marker"), ROUTING_TABLE)
def test_routing_table_twelve_messages(
    assistant_deps: dict[str, Any],
    message: str,
    expected_bot: str,
    expected_marker: str,
) -> None:
    graph = build_assistant_graph(
        llm=assistant_deps["llm"],
        nps_store=assistant_deps["nps_store"],
        rag_service=assistant_deps["rag_service"],
        committee_store=assistant_deps["committee_store"],
        checkpointer=assistant_deps["checkpointer"],
        store=assistant_deps["store"],
        subgraphs={
            "trip_buddy": _stub_subgraph("trip_buddy"),
            "nps_analyst": _stub_subgraph("nps_analyst"),
            "doc_rag": _stub_subgraph("doc_rag"),
            "investment_committee": _stub_subgraph("investment_committee"),
        },
    )
    out = asyncio.run(
        graph.ainvoke(
            {"message": message},
            {"configurable": {"thread_id": f"rt-{hash(message)}", "user_id": assistant_deps["user_id"]}},
        )
    )
    if expected_marker == "clarify":
        assert "clarify" in out["reply"].lower()
        assert not out.get("active_bot")
    else:
        assert out["active_bot"] == expected_bot
        assert expected_marker in out["reply"]


def test_low_confidence_clarify_path_and_user_memory_isolation(assistant_deps: dict[str, Any]) -> None:
    async def _run() -> None:
        llm: ScriptedAssistantLLM = assistant_deps["llm"]
        store = assistant_deps["store"]
        graph = build_assistant_graph(
            llm=llm,
            nps_store=assistant_deps["nps_store"],
            rag_service=assistant_deps["rag_service"],
            committee_store=assistant_deps["committee_store"],
            checkpointer=assistant_deps["checkpointer"],
            store=store,
            subgraphs={
                "trip_buddy": _stub_subgraph("trip_buddy"),
                "nps_analyst": _stub_subgraph("nps_analyst"),
                "doc_rag": _stub_subgraph("doc_rag"),
                "investment_committee": _stub_subgraph("investment_committee"),
            },
        )

        with pytest.raises(ValueError, match="user_id is required"):
            await graph.ainvoke({"message": "What is the return policy?"}, {"configurable": {"thread_id": "t-no-user"}})

        # Low-confidence input routes to clarify without polluting memory
        clarify_out = await graph.ainvoke(
            {"message": "hello there"},
            {"configurable": {"thread_id": "t-clarify", "user_id": "user-a"}},
        )
        assert "clarify" in clarify_out["reply"].lower()
        assert await store.asearch(("assistant", "user-a")) == []

        # Routed message writes only into ("assistant", user_id) namespace
        await graph.ainvoke(
            {"message": "What is the return policy?"},
            {"configurable": {"thread_id": "t-a", "user_id": "user-a"}},
        )
        mem_a = await store.asearch(("assistant", "user-a"))
        mem_b = await store.asearch(("assistant", "user-b"))
        assert len(mem_a) == 1
        assert mem_b == []

    asyncio.run(_run())


def test_assistant_real_subgraphs_doc_rag_and_committee_interrupt_passthrough(
    assistant_deps: dict[str, Any],
) -> None:
    user_uuid = uuid.UUID(assistant_deps["user_id"])
    user = User(user_id=user_uuid, display_name="Supervisor User", has_prefs=True, prefs={})

    graph = build_assistant_graph(
        llm=assistant_deps["llm"],
        nps_store=assistant_deps["nps_store"],
        rag_service=assistant_deps["rag_service"],
        committee_store=assistant_deps["committee_store"],
        checkpointer=assistant_deps["checkpointer"],
        store=assistant_deps["store"],
    )

    app = FastAPI()
    app.state.assistant_graph = graph
    app.include_router(assistant_router, prefix="/api/bots/assistant")
    app.dependency_overrides[get_current_user] = lambda: user
    client = TestClient(app)

    # 1. Real doc-rag subgraph via assistant SSE
    r_doc = client.post(
        "/api/bots/assistant/chat",
        json={"thread_id": "asst-doc", "message": "What is the return policy?"},
    )
    assert r_doc.status_code == 200
    ev_doc = _parse_sse(r_doc.text)
    assert ev_doc[-1]["type"] == "done", ev_doc
    assert "[S1]" in "".join(e["text"] for e in ev_doc if e["type"] == "token")

    # 2. Real investment-committee subgraph interrupt() + resume passthrough via assistant SSE
    r1 = client.post(
        "/api/bots/assistant/chat",
        json={"thread_id": "asst-ic", "message": "Evaluate LDG at 2.5%"},
    )
    assert r1.status_code == 200
    ev1 = _parse_sse(r1.text)
    assert ev1[-1]["type"] == "done"
    intr = next(e["interrupt"] for e in ev1 if e["type"] == "interrupt")
    assert intr["kind"] == "approval"
    assert intr["id"] == intr["payload"]["payload_hash"]

    r2 = client.post(
        "/api/bots/assistant/resume",
        json={"thread_id": "asst-ic", "interrupt_id": intr["id"], "resume": {"action": "approve"}},
    )
    assert r2.status_code == 200
    ev2 = _parse_sse(r2.text)
    assert ev2[-1]["type"] == "done"
    reply2 = "".join(e["text"] for e in ev2 if e["type"] == "token")
    assert "BUY" in reply2
    assert len(assistant_deps["committee_store"].decisions) == 1
