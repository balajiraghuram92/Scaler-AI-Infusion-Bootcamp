"""Offline tests for investment_committee: parallel seats, debate, risk/confidence gates, HITL, Postgres schema."""

import json
import uuid
from decimal import Decimal
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from bots.investment_committee.debate import validate_points
from bots.investment_committee.devil_judge import review_debate
from bots.investment_committee.graph import build_committee_graph
from bots.investment_committee.risk import apply_confidence_floor, apply_risk_gate, assess_risk
from bots.investment_committee.router import router as committee_router
from bots.investment_committee.schemas import CitationError, Point, load_companies
from bots.investment_committee.seats import annual_volatility, rsi, sma, technical_tilt
from bots.investment_committee.state import merge_seat_opinions
from bots.investment_committee.store import CommitteeDecisionRow, InMemoryCommitteeStore, PostgresCommitteeStore
from core.users import User, get_current_user
from tests.investment_committee.fakes import RoutedCommitteeFakeChat, standard_committee_rules


def _parse_sse(text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for block in text.split("\n\n"):
        for line in block.splitlines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:].strip()))
    return events


def test_seat_reducer_merges_and_sorts_deterministically() -> None:
    merged = merge_seat_opinions(
        [{"seat": "risk", "stance": "OLD"}, {"seat": "technical", "stance": "BULLISH"}],
        [{"seat": "fundamental", "stance": "REVIEWED"}, {"seat": "risk", "stance": "PASS_PRECHECK"}],
    )
    assert [m["seat"] for m in merged] == ["fundamental", "risk", "technical"]
    assert merged[1]["stance"] == "PASS_PRECHECK"


def test_technical_indicators_and_risk_gates() -> None:
    closes = [100.0 + i * 0.5 for i in range(210)]
    assert sma(closes, 50) is not None
    assert rsi(closes) == 100.0
    assert annual_volatility(closes) is not None
    assert technical_tilt(closes)["tilt"] == "BULLISH"

    companies = load_companies()
    ktx = companies["KTX"]
    report = assess_risk(ktx, Decimal("2"))
    assert report.passed is False
    assert any("ILLIQUID" in b for b in report.breaches)

    assert apply_risk_gate("BUY", False) == ("PASS", True)
    assert apply_confidence_floor("BUY", 40, floor=50) == ("PASS", True)
    assert apply_confidence_floor("BUY", 80, floor=50) == ("BUY", False)


def test_citation_validation_and_devil_judge_risk_override() -> None:
    with pytest.raises(CitationError):
        validate_points([Point(text="Uncited claim", fact_ids=[])], {"F-01"})

    companies = load_companies()
    ldg = companies["LDG"]
    llm = RoutedCommitteeFakeChat(rules=standard_committee_rules(judge_verdict="BUY"))
    out = review_debate(llm, ldg, "PASS", risk_passed=False, transcript=[])
    assert out["final_decision"] == "PASS"


def test_clean_pass_skips_hitl_and_writes_per_user_audit(committee_store: InMemoryCommitteeStore) -> None:
    llm = RoutedCommitteeFakeChat(rules=standard_committee_rules(chair_decision="PASS", chair_confidence=85))
    graph = build_committee_graph(llm, committee_store)

    res = graph.invoke(
        {"message": "Evaluate LDG at 2%"},
        {"configurable": {"thread_id": "t-pass", "user_id": "user-1"}},
    )
    assert len(res["seat_opinions"]) == 3
    assert res["rounds"] == 2
    assert res["verdict"]["final_decision"] == "PASS"
    assert len(committee_store.list_decisions("user-1")) == 1
    assert committee_store.list_decisions("user-2") == []


def test_low_confidence_routes_to_devil_judge_and_hitl(committee_store: InMemoryCommitteeStore) -> None:
    llm = RoutedCommitteeFakeChat(
        rules=standard_committee_rules(chair_decision="BUY", chair_confidence=35, judge_verdict="HOLD")
    )
    graph = build_committee_graph(llm, committee_store)

    out = graph.invoke(
        {"message": "Should we buy LDG at 2%?"},
        {"configurable": {"thread_id": "t-low-conf", "user_id": "user-1"}},
    )
    assert "__interrupt__" in out
    assert out["verdict"]["needs_review"] is True
    assert out["verdict"]["final_decision"] == "PASS"
    assert committee_store.decisions == []  # zero side effects above interrupt()


def test_committee_fastapi_mount_hitl_approve_and_tamper_guard(committee_store: InMemoryCommitteeStore) -> None:
    llm = RoutedCommitteeFakeChat(
        rules=standard_committee_rules(chair_decision="BUY", chair_confidence=85, judge_verdict="BUY")
    )
    graph = build_committee_graph(llm, committee_store)
    user = User(user_id=uuid.uuid4(), display_name="PM Lead", has_prefs=True, prefs={})

    app = FastAPI()
    app.state.committee_graph = graph
    app.include_router(committee_router, prefix="/api/bots/investment-committee")
    app.dependency_overrides[get_current_user] = lambda: user
    client = TestClient(app)

    r1 = client.post(
        "/api/bots/investment-committee/chat",
        json={"thread_id": "ic-1", "message": "Evaluate LDG at 2.5%"},
    )
    assert r1.status_code == 200
    ev1 = _parse_sse(r1.text)
    assert ev1[-1]["type"] == "done"
    intr = next(e["interrupt"] for e in ev1 if e["type"] == "interrupt")
    assert intr["kind"] == "approval"
    assert intr["id"] == intr["payload"]["payload_hash"]
    assert committee_store.decisions == []

    r2 = client.post(
        "/api/bots/investment-committee/resume",
        json={"thread_id": "ic-1", "interrupt_id": intr["id"], "resume": {"action": "approve"}},
    )
    assert r2.status_code == 200
    ev2 = _parse_sse(r2.text)
    assert ev2[-1]["type"] == "done"
    reply2 = "".join(e["text"] for e in ev2 if e["type"] == "token")
    assert "BUY" in reply2
    assert len(committee_store.decisions) == 1
    assert committee_store.decisions[0]["user_id"] == str(user.user_id)

    # Tampered interrupt_id on a second thread must reject BUY -> PASS
    r3 = client.post(
        "/api/bots/investment-committee/chat",
        json={"thread_id": "ic-2", "message": "Evaluate LDG at 2.0%"},
    )
    _ = _parse_sse(r3.text)
    r4 = client.post(
        "/api/bots/investment-committee/resume",
        json={"thread_id": "ic-2", "interrupt_id": "bad-hash", "resume": {"action": "approve"}},
    )
    ev4 = _parse_sse(r4.text)
    reply4 = "".join(e["text"] for e in ev4 if e["type"] == "token")
    assert "PASS" in reply4

    # Verify Postgres schema contract
    assert hasattr(CommitteeDecisionRow, "payload_hash")
    assert hasattr(CommitteeDecisionRow, "audit_json")
    assert hasattr(PostgresCommitteeStore, "save_decision")
