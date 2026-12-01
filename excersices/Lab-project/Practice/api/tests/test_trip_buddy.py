import asyncio
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import uuid

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from langchain_core.messages import ToolMessage
from pydantic import ValidationError

API_DIR = Path(__file__).resolve().parents[1]
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://postgres:postgres@127.0.0.1:5433/trip_buddy")
os.environ.setdefault("LANGSMITH_TRACING", "false")

from booking_agent.main import app as booking_app
from bots.trip_buddy.graph import (
    MAX_REPLANS,
    _filter_allowed_tools,
    _sanitize_citations,
    route_after_approval,
)
from bots.trip_buddy.router import ChatRequest, _require_thread_owner
from bots.trip_buddy.store import computer_payload_hash, save_booking
from bots.trip_buddy.tools import TOOLS, _matches_word, compute_trip_cost
from core.llminfo import extract_text


def test_compute_trip_cost_math_and_bounds() -> None:
    """Verify deterministic room-splitting (2/room ceiling) and zero/negative bounds."""
    res = compute_trip_cost.func(
        travel_cost_per_person=1200,
        room_price_per_night=2000,
        daily_spend_per_person=800,
        people=5,
        nights=2,
    )
    assert res["rooms"] == 3
    assert res["stay_share_per_person"] == 2400
    assert res["food_total_per_person"] == 1600
    assert res["total_per_person"] == 5200

    with pytest.raises(ValueError):
        compute_trip_cost.func(1000, 2000, 800, people=0, nights=2)


def test_payload_hash_order_independent_and_tamper_rejected() -> None:
    """Verify canonical SHA-256 ignores key order and save_booking rejects tampered totals before DB access."""
    p1 = {
        "place_id": "GOA",
        "stay_id": 2,
        "stay_name": "Palm Grove",
        "nights": 2,
        "people": 2,
        "total_per_person": 3900,
    }
    p2 = dict(reversed(list(p1.items())))
    h1 = computer_payload_hash(p1)
    assert h1 == computer_payload_hash(p2)

    tampered = {**p1, "payload_hash": h1, "total_per_person": 1}
    with pytest.raises(ValueError, match="payload_hash"):
        save_booking(uuid.uuid4(), tampered)


def test_word_boundary_destination_match() -> None:
    """Verify word-boundary matching avoids partial-word false positives like GOA in GOAL."""
    assert _matches_word("GOA", "My career GOAL") is False
    assert _matches_word("GOA", "Plan a 3-day trip to Goa!") is True


def test_citation_sanitizer_strips_hallucinated_tags() -> None:
    """Verify C11 citation guardrail keeps retrieved [doc_id] tags and strips unretrieved ones."""
    msgs = [
        ToolMessage(
            content=json.dumps([{"doc_id": "goa-season", "content": "Monsoon July"}]),
            name="search_travel_tips_tool",
            tool_call_id="call-1",
        )
    ]
    cleaned = _sanitize_citations(
        "Avoid swimming in July [goa-season] and skip [goa-fake-99]!",
        msgs,
    )
    assert "[goa-season]" in cleaned
    assert "[goa-fake-99]" not in cleaned


def test_extract_text_handles_content_blocks() -> None:
    """Verify Anthropic structured content block lists normalize to clean text without tool_use blocks."""
    blocks = [
        {"type": "text", "text": "Hello "},
        {"type": "tool_use", "id": "1"},
        {"type": "text", "text": "Goa!"},
    ]
    assert extract_text(blocks) == "Hello Goa!"


def test_mcp_tool_allow_list_blocks_rogue_tool() -> None:
    """Verify client-side MCP allow-list drops unapproved tools before LLM binding."""
    rogue = SimpleNamespace(name="delete_all_bookings")
    filtered = _filter_allowed_tools([*TOOLS, rogue])
    names = [t.name for t in filtered]
    assert "delete_all_bookings" not in names
    assert len(names) == 5


def test_thread_ownership_and_message_length_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify C1/R3 cross-user thread hijack returns 403 and C10 rejects >2000-char messages."""
    owners: dict[str, uuid.UUID] = {}

    def fake_claim(thread_id: str, user_id: uuid.UUID) -> bool:
        existing = owners.setdefault(thread_id, user_id)
        return existing == user_id

    monkeypatch.setattr("bots.trip_buddy.router.claim_thread", fake_claim)

    asha = SimpleNamespace(user_id=uuid.uuid4(), display_name="Asha")
    ravi = SimpleNamespace(user_id=uuid.uuid4(), display_name="Ravi")

    asyncio.run(_require_thread_owner("thr-1", asha, allow_claim=True))
    asyncio.run(_require_thread_owner("thr-1", asha, allow_claim=True))
    with pytest.raises(HTTPException) as exc:
        asyncio.run(_require_thread_owner("thr-1", ravi, allow_claim=True))
    assert exc.value.status_code == 403

    with pytest.raises(ValidationError):
        ChatRequest(thread_id="thr-1", message="x" * 2001)


def test_route_after_approval_and_max_replans() -> None:
    """Verify approval routing and C10 MAX_REPLANS cap."""
    assert route_after_approval({"decision": "approve", "replan_count": 0}) == "book_trip"
    assert route_after_approval({"decision": "reject", "replan_count": 1}) == "planner"
    assert route_after_approval({"decision": "reject", "replan_count": MAX_REPLANS}) == "__end__"


def test_booking_agent_a2a_card_auth_and_hash_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify A2A Agent Card discovery, fail-closed 403 auth, and 400 payload_hash rejection."""
    monkeypatch.setenv("BOOKING_AGENT_SECRET", "test-secret")
    client = TestClient(booking_app)

    card = client.get("/.well-known/agent.json")
    assert card.status_code == 200
    assert card.json()["skills"][0]["id"] == "confirm_booking"

    unauth = client.post(
        "/tasks/send",
        json={"task_id": "t1", "user_id": str(uuid.uuid4()), "payload": {}},
    )
    assert unauth.status_code == 403

    bad_hash = client.post(
        "/tasks/send",
        headers={"X-Agent-Secret": "test-secret"},
        json={"task_id": "t1", "user_id": str(uuid.uuid4()), "payload": {"payload_hash": "bad"}},
    )
    assert bad_hash.status_code == 400
