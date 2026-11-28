"""Committee: debate stops at 2 rounds, the risk gate overrides a BUY, uncited arguments never reach the chair."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from app.committee.debate import MAX_DEBATE_ROUNDS
from app.committee.graph import build_committee_graph, run_committee
from app.committee.risk import assess_risk
from helpers import RecordingFakeChat, argument, chair


def build(llm, companies, tmp_path):
    return build_committee_graph(llm, companies, tmp_path / "records", model_name="scripted")


def test_debate_stops_after_two_rounds(companies, tmp_path):
    llm = RecordingFakeChat(responses=[
        argument(("Revenue grew 24% and net debt is zero.", ["F-01"])),  # bull, round 1
        argument(("Growth may not last.", ["F-03"])),                     # bear, round 1
        argument(("Churn fell to 3%.", ["F-02"])),                        # bull, round 2
        argument(("Launch timing is one data point.", ["F-03"])),         # bear, round 2
        chair("BUY", "F-01"),
    ])
    final = run_committee(build(llm, companies, tmp_path), "IC-04", "LDG", "3", actor="analyst-01")

    assert MAX_DEBATE_ROUNDS == 2
    assert len(llm.seen) == 5  # 2 rounds x 2 analysts + 1 chair; no third round
    assert [(t["round"], t["stance"]) for t in final["transcript"]] == [(1, "bull"), (1, "bear"), (2, "bull"), (2, "bear")]
    assert final["rounds"] == 2
    done = [e["node"] for e in final["audit"] if e["kind"] == "node_done"]
    assert done == ["research", "bull", "bear", "bull", "bear", "risk_officer", "chair", "write_record"]  # bull and bear once per round
    assert final["record"]["status"] == "decided"
    assert final["record"]["final_decision"] == "BUY"
    saved = json.loads(Path(final["record_path"]).read_text(encoding="utf-8"))
    assert saved["requested_by"] == "analyst-01"


def test_risk_breach_turns_a_buy_into_a_pass(companies, tmp_path):
    llm = RecordingFakeChat(responses=[
        argument(("Strong growth.", ["F-01"])),
        argument(("Net debt is high.", ["F-02"])),
        argument(("Strong growth.", ["F-01"])),
        argument(("Net debt is high.", ["F-02"])),
        chair("BUY", "F-01"),
    ])
    final = run_committee(build(llm, companies, tmp_path), "IC-03", "LDG", "6", actor="analyst-01")

    assert final["risk"]["passed"] is False
    assert final["risk"]["breaches"][0].startswith("POSITION_ABOVE")
    assert final["verdict"]["llm_decision"] == "BUY"
    assert final["verdict"]["final_decision"] == "PASS"
    assert final["verdict"]["overridden_by_risk"] is True


def test_uncited_argument_ends_in_a_no_decision_record(companies, tmp_path):
    uncited = argument(("Looks good.", []))
    llm = RecordingFakeChat(responses=[uncited, uncited, uncited])
    final = run_committee(build(llm, companies, tmp_path), "IC-04", "LDG", "3", actor="analyst-01")

    assert len(llm.seen) == 3  # first try and 2 retries on the bull analyst, then escalation
    assert final["escalation"]["node"] == "bull"
    assert final["record"]["status"] == "no_decision"
    assert final["record"]["final_decision"] == "NO_DECISION"


@pytest.mark.parametrize(("company", "pct", "prefix"), [
    ("LDG", "6", "POSITION_ABOVE"),
    ("BLC", "3", "ILLIQUID_BELOW"),
])
def test_risk_limits_are_python_checks(companies, company, pct, prefix):
    report = assess_risk(companies[company], Decimal(pct))
    assert report.passed is False
    assert report.breaches[0].startswith(prefix)


def test_position_at_the_limit_passes(companies):
    assert assess_risk(companies["LDG"], Decimal("3")).passed is True  # 3% single-name cap (28 Nov)


def test_volatility_above_the_ceiling_breaches(companies):
    volatile = companies["LDG"].model_copy(update={"volatility_pct": Decimal("70")})
    report = assess_risk(volatile, Decimal("2"))
    assert report.breaches == ["VOLATILITY_ABOVE_60_PCT"]

