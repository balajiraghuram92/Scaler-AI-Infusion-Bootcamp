"""Committee flags (28 Nov): each optional node runs only when its flag is on, and each path is shown by one test.
Also: field-level read scoping, and decision records in the requester's own folder."""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.committee.flags import NO_FLAGS, CommitteeFlags
from app.committee.graph import READS, build_committee_graph, run_committee, scoped_view
from app.committee.record import read_record
from helpers import RecordingFakeChat, argument, chair, reply

BULL_BEAR = [
    argument(("Revenue grew 24% and net debt is zero.", ["F-01"])),
    argument(("Growth may not last.", ["F-03"])),
    argument(("Churn fell to 3%.", ["F-02"])),
    argument(("Launch timing is one data point.", ["F-03"])),
]


class ListSink:
    def __init__(self) -> None:
        self.spans: list[dict] = []

    def export(self, spans: list[dict]) -> None:
        self.spans.extend(spans)


def build(llm, companies, tmp_path, flags=NO_FLAGS):
    return build_committee_graph(llm, companies, tmp_path / "records", model_name="scripted", flags=flags)


def done_nodes(final):
    return [e["node"] for e in final["audit"] if e["kind"] == "node_done"]


def test_default_flags_add_no_nodes(companies, tmp_path):
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("BUY", "F-01")])
    final = run_committee(build(llm, companies, tmp_path), "IC-01", "LDG", "2", actor="analyst-01")
    assert done_nodes(final) == ["research", "bull", "bear", "bull", "bear", "risk_officer", "chair", "write_record"]


def test_sizing_path_sizes_the_request_before_the_risk_officer(companies, tmp_path):
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("BUY", "F-01")])
    flags = CommitteeFlags(sizing=True)
    final = run_committee(build(llm, companies, tmp_path, flags), "IC-03", "LDG", "6", actor="analyst-01",
                          conviction="0.5")

    nodes = done_nodes(final)
    assert nodes.index("size") < nodes.index("risk_officer")
    assert final["sized_pct"] == "3.0"  # 6 x 0.5 = 3, which is exactly the single-name cap
    assert final["risk"]["passed"] is True  # the risk officer checks the sized position, not the 6% request
    assert final["verdict"]["final_decision"] == "BUY"


def test_negotiation_path_negotiates_and_flags_disagreement(companies, tmp_path):
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("BUY", "F-01")])
    flags = CommitteeFlags(sizing=True, negotiation=True)
    final = run_committee(build(llm, companies, tmp_path, flags), "IC-03", "LDG", "6", actor="analyst-01")

    assert final["negotiation"]["rounds"] == 3  # PM 6 never meets the risk line of 3 within the tolerance
    assert final["negotiation"]["needs_review"] is True
    assert final["sized_pct"] == "3.0"  # falls back to the risk officer's size, capped


def test_negotiation_without_sizing_is_refused():
    with pytest.raises(ValueError):
        CommitteeFlags(negotiation=True)


def test_contract_net_path_awards_a_focus_seat_before_debate(companies, tmp_path):
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("PASS", "F-01")])
    flags = CommitteeFlags(contract_net=True)
    final = run_committee(build(llm, companies, tmp_path, flags), "IC-11", "KTX", "2", actor="analyst-01")

    assert done_nodes(final)[:2] == ["research", "allocate"]
    assert final["focus_seat"] == "risk"  # KTX volatility 52% gives the risk seat the highest confidence
    assert {b["seat"] for b in final["contract_net"]["bids"]} == {"bull", "bear", "risk"}
    assert all(isinstance(b["confidence"], str) for b in final["contract_net"]["bids"])  # JSON-safe


def test_devil_judge_path_can_downgrade_a_buy(companies, tmp_path):
    devil = reply({"weakest_claim": "Launch timing is thin.", "fact_ids": ["F-03"]})
    judge = reply({"verdict": "SELL", "rationale": "Churn data is one quarter old.", "cited_fact_ids": ["F-02"]})
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("BUY", "F-01"), devil, judge])
    flags = CommitteeFlags(devil_judge=True)
    final = run_committee(build(llm, companies, tmp_path, flags), "IC-01", "LDG", "2", actor="analyst-01")

    assert done_nodes(final)[-2:] == ["review", "write_record"]
    assert final["verdict"]["review"]["judge_verdict"] == "SELL"
    assert final["verdict"]["final_decision"] == "PASS"
    assert final["verdict"]["review"]["changed"] is True


def test_judge_cannot_upgrade_a_chair_pass(companies, tmp_path):
    devil = reply({"weakest_claim": "Launch timing is thin.", "fact_ids": ["F-03"]})
    judge = reply({"verdict": "BUY", "rationale": "Growth is strong.", "cited_fact_ids": ["F-01"]})
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("PASS", "F-01"), devil, judge])
    flags = CommitteeFlags(devil_judge=True)
    final = run_committee(build(llm, companies, tmp_path, flags), "IC-01", "LDG", "2", actor="analyst-01")

    assert final["verdict"]["review"]["judge_verdict"] == "BUY"  # the judge disagreed, and that is recorded
    assert final["verdict"]["final_decision"] == "PASS"  # but a PASS stays a PASS
    assert final["verdict"]["review"]["changed"] is False


def test_retention_lists_old_records_and_deletes_nothing(companies, tmp_path):
    old_folder = tmp_path / "records" / "analyst-01"
    old_folder.mkdir(parents=True)
    old = old_folder / "old-record.json"
    old.write_text("{}", encoding="utf-8")
    stamp = (datetime.now(timezone.utc) - timedelta(days=100)).timestamp()
    os.utime(old, (stamp, stamp))

    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("BUY", "F-01")])
    flags = CommitteeFlags(retention_days=30)
    final = run_committee(build(llm, companies, tmp_path, flags), "IC-01", "LDG", "2", actor="analyst-01")

    assert final["retention_due"] == ["old-record.json"]
    assert old.exists()  # dry run


def test_export_sends_one_span_per_audit_event_with_ids_only(companies, tmp_path):
    sink = ListSink()
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("BUY", "F-01")])
    flags = CommitteeFlags(span_sink=sink)
    final = run_committee(build(llm, companies, tmp_path, flags), "IC-01", "LDG", "2", actor="analyst-01")

    assert final["exported_spans"] == len(final["audit"]) == len(sink.spans)
    assert "write_record.node_done" in {s["name"] for s in sink.spans}
    assert all(set(s["attributes"]) == {"run.key", "enduser.id", "audit.seq", "audit.at"} for s in sink.spans)


def test_each_node_sees_only_the_fields_it_reads(companies):
    state = {"company": {}, "position_pct": "2", "transcript": [{"x": 1}], "verdict": {}, "audit": [], "case_id": "c"}
    view = scoped_view(state, "risk_officer")
    assert set(view) <= set(READS["risk_officer"])
    assert "transcript" not in view and "verdict" not in view and "audit" not in view


def test_records_live_in_the_requesters_folder(companies, tmp_path):
    llm = RecordingFakeChat(responses=[*BULL_BEAR, chair("BUY", "F-01")])
    final = run_committee(build(llm, companies, tmp_path), "IC-01", "LDG", "2", actor="analyst-01")

    assert Path(final["record_path"]).parent.name == "analyst-01"
    assert read_record(tmp_path / "records", "analyst-01", final["record"]["decision_id"]) is not None
    assert read_record(tmp_path / "records", "analyst-02", final["record"]["decision_id"]) is None
