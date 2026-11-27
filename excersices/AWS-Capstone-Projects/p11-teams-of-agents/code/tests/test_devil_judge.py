"""Devil and judge (site 8.4): the critique and the verdict cite real fact ids; HOLD and SELL map to PASS;
a failed risk gate cannot be overruled into BUY."""

import json

import pytest

from app.committee.devil_judge import review_debate
from app.core.citations import CitationError
from helpers import RecordingFakeChat

TRANSCRIPT = [
    {"round": 1, "stance": "bull", "points": [{"text": "Margins are strong.", "fact_ids": ["F-01"]}]},
    {"round": 1, "stance": "bear", "points": [{"text": "Debt is rising.", "fact_ids": ["F-02"]}]},
]


def critique(fact_ids):
    return json.dumps({"weakest_claim": "Margins will hold.", "fact_ids": fact_ids})


def judge(verdict, fact_ids):
    return json.dumps({"verdict": verdict, "rationale": "Checked both sides.", "cited_fact_ids": fact_ids})


def facts_of(companies):
    company = companies["LDG"]
    return company, [f.fact_id for f in company.facts]


def test_confirmed_buy_makes_two_calls_and_does_not_change(companies):
    company, ids = facts_of(companies)
    llm = RecordingFakeChat(responses=[critique([ids[0]]), judge("BUY", [ids[0]])])

    result = review_debate(llm, company, "BUY", True, TRANSCRIPT)

    assert len(llm.seen) == 2
    assert result["final_decision"] == "BUY"
    assert result["changed"] is False


def test_judge_hold_maps_to_pass_and_is_marked_changed(companies):
    company, ids = facts_of(companies)
    llm = RecordingFakeChat(responses=[critique([ids[0]]), judge("HOLD", [ids[1]])])

    result = review_debate(llm, company, "BUY", True, TRANSCRIPT)

    assert result["judge_verdict"] == "HOLD"
    assert result["final_decision"] == "PASS"
    assert result["changed"] is True


def test_judge_buy_cannot_beat_a_failed_risk_gate(companies):
    company, ids = facts_of(companies)
    llm = RecordingFakeChat(responses=[critique([ids[0]]), judge("BUY", [ids[0]])])

    result = review_debate(llm, company, "PASS", False, TRANSCRIPT)

    assert result["final_decision"] == "PASS"
    assert result["changed"] is False


def test_a_critique_without_a_fact_is_refused(companies):
    company, _ = facts_of(companies)
    with pytest.raises(CitationError):
        review_debate(RecordingFakeChat(responses=[critique([])]), company, "BUY", True, TRANSCRIPT)


def test_a_judge_citing_an_unknown_fact_is_refused(companies):
    company, ids = facts_of(companies)
    llm = RecordingFakeChat(responses=[critique([ids[0]]), judge("BUY", ["F-99"])])
    with pytest.raises(CitationError):
        review_debate(llm, company, "BUY", True, TRANSCRIPT)
