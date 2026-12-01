import json
from types import SimpleNamespace
import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
import pytest

from bots.trip_buddy import graph as tb_graph
from bots.trip_buddy import router as tb_router
from bots.trip_buddy.tools import TripRequest
from core.observability import RequestIdMiddleware
from core.users import get_current_user, get_db
from tests.conftest import FakeToolCallingLLM, make_fake_trip_tools


def test_chat_missing_and_invalid_user_header_return_401() -> None:
    """Security: Missing, malformed, or unknown X-User-Id must fail with HTTP 401."""

    class _EmptyDb:
        def get(self, *_args) -> None:
            return None

    def fake_get_db():
        yield _EmptyDb()

    app = FastAPI()
    app.include_router(tb_router.router, prefix="/api/bots/trip-buddy")
    app.dependency_overrides[get_db] = fake_get_db
    client = TestClient(app)

    r_missing = client.post(
        "/api/bots/trip-buddy/chat",
        json={"thread_id": "t1", "message": "Hi"},
    )
    assert r_missing.status_code == 401

    r_bad_uuid = client.post(
        "/api/bots/trip-buddy/chat",
        headers={"X-User-Id": "not-a-uuid"},
        json={"thread_id": "t1", "message": "Hi"},
    )
    assert r_bad_uuid.status_code == 401

    r_unknown = client.post(
        "/api/bots/trip-buddy/chat",
        headers={"X-User-Id": str(uuid.uuid4())},
        json={"thread_id": "t1", "message": "Hi"},
    )
    assert r_unknown.status_code == 401


def test_chat_sse_contract_and_streamed_citation_filter(monkeypatch: pytest.MonkeyPatch) -> None:
    """R2/R8: Full SSE /chat stream filters hallucinated citations live and ends with done after interrupt."""
    llm = FakeToolCallingLLM(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "search_stays", "args": {"place_id": "GOA"}, "id": "c1"},
                    {"name": "search_travel_tips_tool", "args": {"query": "goa", "place_id": "GOA"}, "id": "c2"},
                ],
            ),
            AIMessage(content="Stay at Palm Grove [goa-monsoon-1] and avoid [goa-fake-9]."),
        ]
    )

    async def fake_extract(_msg: str) -> TripRequest:
        return TripRequest(destination="Goa", nights=2, people=2)

    monkeypatch.setattr(tb_graph, "get_llm", lambda **kw: llm)
    monkeypatch.setattr(tb_graph, "_extract_trip_request", fake_extract)
    monkeypatch.setattr(
        tb_graph,
        "lookup_destination",
        SimpleNamespace(invoke=lambda _args: {"found": True, "place_id": "GOA"}),
    )
    monkeypatch.setattr(tb_graph, "_load_db_user_prefs", lambda _uid: (True, {"food": "Vegetarian"}))
    monkeypatch.setattr(
        tb_graph,
        "build_plan_from_db",
        lambda **_kw: {
            "place_name": "Goa",
            "best_months": "Nov-Feb",
            "stay_name": "Palm Grove",
            "room_price": 2000,
            "interrupt": {"id": "int-1", "kind": "approval", "title": "Book", "details": [], "payload": {}},
        },
    )
    monkeypatch.setattr(tb_router, "claim_thread", lambda _tid, _uid: True)

    graph = tb_graph.build_trip_graph(
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        tools=make_fake_trip_tools(),
    )

    app = FastAPI()
    app.add_middleware(RequestIdMiddleware)
    app.include_router(tb_router.router, prefix="/api/bots/trip-buddy")
    uid = uuid.uuid4()
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(user_id=uid, display_name="Asha")
    app.state.trip_graph = graph

    client = TestClient(app)
    resp = client.post(
        "/api/bots/trip-buddy/chat",
        json={"thread_id": "thr-sse", "message": "Plan Goa"},
    )
    assert resp.status_code == 200
    assert "X-Request-Id" in resp.headers

    events = [
        json.loads(line.removeprefix("data: "))
        for line in resp.text.splitlines()
        if line.startswith("data: ")
    ]
    types = [e["type"] for e in events]
    assert "interrupt" in types
    assert types[-1] == "done"

    streamed_text = "".join(e["text"] for e in events if e["type"] == "token")
    assert "[goa-monsoon-1]" in streamed_text
    assert "[goa-fake-9]" not in streamed_text
