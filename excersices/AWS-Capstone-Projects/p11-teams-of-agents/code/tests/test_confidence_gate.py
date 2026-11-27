"""Confidence floor (site 8.1, 50): a chair recommendation below the floor becomes PASS and is marked for review.
On by default (CommitteeFlags.confidence_floor = 50); 0 turns it off. Boundary: exactly 50 is not downgraded."""

import pytest

from app.committee.flags import CommitteeFlags
from app.committee.graph import build_committee_graph, run_committee
from app.committee.risk import apply_confidence_floor
from helpers import RecordingFakeChat, argument, chair, reply

BULL_BEAR = [
    argument(("Revenue grew 24% and net debt is zero.", ["F-01"])),
    argument(("Growth may not last.", ["F-03"])),
    argument(("Churn fell to 3%.", ["F-02"])),
    argument(("Launch timing is one data point.", ["F-03"])),
]


def run(companies, tmp_path, chair_reply, flags=None):
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair_reply])
    graph = build_committee_graph(llm, companies, tmp_path / "records", model_name="scripted",
                                  flags=flags or CommitteeFlags())
    return run_committee(graph, "IC-01", "LDG", "2", actor="analyst-01")


def test_low_confidence_buy_is_downgraded_to_pass_and_sent_to_review(companies, tmp_path):
    final = run(companies, tmp_path, chair("BUY", "F-01", confidence=40))

    assert final["verdict"]["llm_decision"] == "BUY"
    assert final["verdict"]["final_decision"] == "PASS"
    assert final["verdict"]["needs_review"] is True
    assert final["record"]["final_decision"] == "PASS"


def test_exactly_fifty_is_not_downgraded(companies, tmp_path):
    final = run(companies, tmp_path, chair("BUY", "F-01", confidence=50))

    assert final["verdict"]["final_decision"] == "BUY"
    assert final["verdict"]["needs_review"] is False


def test_gate_is_on_by_default(companies, tmp_path):
    assert CommitteeFlags().confidence_floor == 50
    final = run(companies, tmp_path, chair("PASS", "F-01", confidence=10))

    assert final["verdict"]["needs_review"] is True  # a PASS below the floor is still sent to a person


def test_floor_zero_turns_the_gate_off(companies, tmp_path):
    final = run(companies, tmp_path, chair("BUY", "F-01", confidence=10), CommitteeFlags(confidence_floor=0))

    assert final["verdict"]["final_decision"] == "BUY"
    assert final["verdict"]["needs_review"] is False


def test_risk_override_and_low_confidence_both_end_in_pass(companies, tmp_path):
    # 6% request breaches the 3% cap, so the risk gate overrides first; the floor then also marks it for review
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("BUY", "F-01", confidence=90)])
    graph = build_committee_graph(llm, companies, tmp_path / "records", model_name="scripted")
    final = run_committee(graph, "IC-01", "LDG", "6", actor="analyst-01")

    assert final["verdict"]["overridden_by_risk"] is True
    assert final["verdict"]["needs_review"] is False
    assert final["verdict"]["final_decision"] == "PASS"


def test_missing_confidence_fails_the_chair_and_escalates(companies, tmp_path):
    no_confidence = reply({"decision": "BUY", "rationale": "no confidence given", "cited_fact_ids": ["F-01"]})
    llm = RecordingFakeChat(responses=[*BULL_BEAR, no_confidence, no_confidence, no_confidence])
    graph = build_committee_graph(llm, companies, tmp_path / "records", model_name="scripted")
    final = run_committee(graph, "IC-01", "LDG", "2", actor="analyst-01")

    assert final["status"] == "escalated"
    assert final["escalation"]["node"] == "chair"
    assert "verdict" not in final


def test_floor_must_be_a_percentage():
    with pytest.raises(ValueError):
        CommitteeFlags(confidence_floor=101)
    with pytest.raises(ValueError):
        CommitteeFlags(confidence_floor=-1)


def test_pure_gate_function():
    assert apply_confidence_floor("BUY", 49) == ("PASS", True)
    assert apply_confidence_floor("BUY", 50) == ("BUY", False)
    assert apply_confidence_floor("BUY", 0, floor=0) == ("BUY", False)
