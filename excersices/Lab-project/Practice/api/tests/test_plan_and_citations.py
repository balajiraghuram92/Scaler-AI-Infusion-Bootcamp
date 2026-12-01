import json
from types import SimpleNamespace
from typing import Any

from langchain_core.messages import ToolMessage
import pytest

from bots.trip_buddy import store
from bots.trip_buddy.graph import _collect_retrieved_doc_ids, _pick_recommended_stay
from bots.trip_buddy.router import _CitationFilter
from bots.trip_buddy.store import build_plan_from_db, trip_cost
from bots.trip_buddy.tools import compute_trip_cost


def test_trip_cost_single_formula() -> None:
    """R10: Verify trip_cost matches compute_trip_cost and rejects invalid bounds."""
    expected = compute_trip_cost.func(1200, 2000, 800, people=5, nights=2)
    assert trip_cost(1200, 2000, 800, 5, 2) == expected
    with pytest.raises(ValueError):
        trip_cost(1200, 2000, 800, people=0, nights=2)


def test_pick_recommended_stay_matches_reply() -> None:
    """R1: Match stay_name in reply across JSON string and MCP content blocks."""
    rows = [
        {"stay_id": 1, "stay_name": "Palm Grove", "room_price_per_night": 2000},
        {"stay_id": 2, "stay_name": "Taj Exotica", "room_price_per_night": 6000},
    ]
    msg_str = ToolMessage(name="search_stays", tool_call_id="t1", content=json.dumps(rows))
    assert _pick_recommended_stay("I recommend Palm Grove.", [msg_str]) == 1
    assert _pick_recommended_stay("No hotel named here.", [msg_str]) is None

    msg_blocks = ToolMessage(
        name="search_stays",
        tool_call_id="t2",
        content=[{"type": "text", "text": json.dumps(rows)}],
    )
    assert _pick_recommended_stay("I recommend Palm Grove.", [msg_blocks]) == 1


def test_pick_recommended_stay_prefers_longest_name() -> None:
    """R1: Longest matching stay_name wins so 'Taj' does not shadow 'Taj Exotica'."""
    rows = [
        {"stay_id": 10, "stay_name": "Taj", "room_price_per_night": 3000},
        {"stay_id": 20, "stay_name": "Taj Exotica", "room_price_per_night": 7000},
    ]
    msg = ToolMessage(name="search_stays", tool_call_id="t1", content=json.dumps(rows))
    assert _pick_recommended_stay("Book Taj Exotica for luxury.", [msg]) == 20


def test_citation_filter_streaming() -> None:
    """R2: Streaming filter drops hallucinated tags even when split across token chunks."""
    cf = _CitationFilter({"goa-season"})
    out = cf.feed("swim [goa-se") + cf.feed("ason] not [goa-fake-9].") + cf.flush()
    assert out == "swim [goa-season] not ."


def test_citation_filter_keeps_normal_brackets() -> None:
    """R2: Non-citation brackets pass untouched and incomplete trailing brackets flush on completion."""
    cf = _CitationFilter(set())
    assert cf.feed("[optional] and [x]") == "[optional] and [x]"
    assert cf.feed("[goa-") == ""
    assert cf.flush() == "[goa-"


def test_collect_doc_ids_from_content_blocks() -> None:
    """R2: _collect_retrieved_doc_ids parses MCP content-block lists cleanly."""
    msg = ToolMessage(
        name="search_travel_tips_tool",
        tool_call_id="c1",
        content=[{"type": "text", "text": json.dumps([{"doc_id": "ooty-toy-train", "content": "IRCTC"}])}],
    )
    assert _collect_retrieved_doc_ids([msg]) == {"ooty-toy-train"}


def test_build_plan_from_db_validates_stay_and_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    """R1/R10: Validate stay_id fallback to cheapest, max_room_price cap, missing place, and budget row."""
    fake_place = SimpleNamespace(
        place_id="GOA", name="Goa", trip_type="beach", state="Goa", best_months="Nov-Feb"
    )
    fake_cost = SimpleNamespace(
        place_id="GOA", travel_mode="Train", travel_cost_per_person=1200, daily_spend_per_person=800
    )
    fake_stays = [
        SimpleNamespace(stay_id=1, place_id="GOA", stay_name="Palm Grove", room_price_per_night=2000),
        SimpleNamespace(stay_id=2, place_id="GOA", stay_name="Sea Breeze", room_price_per_night=3500),
    ]

    class _FakeScalars:
        def __init__(self, rows: list[Any]) -> None:
            self._rows = rows

        def all(self) -> list[Any]:
            return self._rows

    class _FakeSession:
        def __enter__(self) -> "_FakeSession":
            return self

        def __exit__(self, *args: Any) -> None:
            return None

        def get(self, model: Any, key: Any) -> Any:
            if model is store.Place:
                return fake_place if key == "GOA" else None
            if model is store.Cost:
                return fake_cost if key == "GOA" else None
            return None

        def scalars(self, stmt: Any) -> _FakeScalars:
            filtered = list(fake_stays)
            for crit in getattr(stmt, "_where_criteria", ()):
                right = getattr(crit, "right", None)
                val = getattr(right, "value", None)
                if isinstance(val, int):
                    filtered = [s for s in filtered if s.room_price_per_night <= val]
            filtered.sort(key=lambda s: s.room_price_per_night)
            return _FakeScalars(filtered)

    monkeypatch.setattr(store, "SessionLocal", lambda: _FakeSession())

    p_unknown_stay = build_plan_from_db("GOA", nights=2, people=2, stay_id=999)
    assert p_unknown_stay["stay_name"] == "Palm Grove"
    assert "max_budget" not in p_unknown_stay["interrupt"]["payload"]
    assert all(row["label"] != "Budget" for row in p_unknown_stay["interrupt"]["details"])

    p_valid = build_plan_from_db("GOA", nights=2, people=2, stay_id=2, max_budget=3000)
    assert p_valid["stay_name"] == "Sea Breeze"
    assert "max_budget" not in p_valid["interrupt"]["payload"]
    assert any(row["label"] == "Budget" for row in p_valid["interrupt"]["details"])

    with pytest.raises(ValueError, match="price cap"):
        build_plan_from_db("GOA", nights=2, people=2, max_room_price=500)

    with pytest.raises(ValueError, match="No place/cost row"):
        build_plan_from_db("ATLANTIS")
