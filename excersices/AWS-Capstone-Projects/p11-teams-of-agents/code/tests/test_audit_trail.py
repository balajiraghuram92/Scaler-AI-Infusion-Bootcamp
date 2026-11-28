"""Audit trail: one node_done event per node, no gaps in sequence numbers, the actor on every event."""

from collections import Counter

from langgraph.types import Command

from app.claims.graph import build_claims_graph, start_claim
from app.claims.store import HumanQueue, Ledger
from helpers import RecordingFakeChat, script_c1001, script_c1002, script_c1004


def build(llm, policy, tmp_path):
    return build_claims_graph(llm, policy, Ledger(tmp_path / "ledger"), HumanQueue(tmp_path / "queue"))


def test_one_done_event_per_node_on_an_approved_claim(policy, claims, tmp_path):
    llm = RecordingFakeChat(responses=script_c1001())
    graph = build(llm, policy, tmp_path)
    config = start_claim(graph, claims["C-1001"], actor="adjuster-07")
    final = graph.get_state(config).values

    assert final["outcome"]["amount"] == "8100.00"
    events = final["audit"]
    done = [e["node"] for e in events if e["kind"] == "node_done"]
    assert done == ["intake", "extract", "match_policy", "check_coverage",
                    "calculate_payable", "flag_fraud", "settle"]
    assert max(Counter(done).values()) == 1
    assert len(events) == len(done) == 7  # one event per node: no failed attempts, no other kinds
    assert [e["seq"] for e in events] == list(range(1, len(events) + 1))
    assert {e["actor"] for e in events} == {"adjuster-07"}
    assert len(llm.seen) == 4  # approve path: intake, extract, match, fraud opinion


def test_rejection_adds_exactly_one_approval_event(policy, claims, tmp_path):
    llm = RecordingFakeChat(responses=script_c1002())
    graph = build(llm, policy, tmp_path)
    config = start_claim(graph, claims["C-1002"], actor="adjuster-07")
    payload_hash = graph.get_state(config).values["proposal"]["hash"]

    graph.invoke(Command(resume={"action": "uphold", "payload_hash": payload_hash}), config)

    events = graph.get_state(config).values["audit"]
    done = [e["node"] for e in events if e["kind"] == "node_done"]
    assert done == ["intake", "extract", "match_policy", "check_coverage",
                    "calculate_payable", "flag_fraud", "human_approval", "settle"]
    assert max(Counter(done).values()) == 1
    assert len(events) == len(done) == 8  # one event per node, including the approval
    assert [e["seq"] for e in events] == list(range(1, len(events) + 1))
    assert len(llm.seen) == 3  # rejection by coverage: no fraud opinion call


def test_cap_applies_end_to_end(policy, claims, tmp_path):
    llm = RecordingFakeChat(responses=script_c1004())
    graph = build(llm, policy, tmp_path)
    config = start_claim(graph, claims["C-1004"], actor="adjuster-07")
    final = graph.get_state(config).values

    assert final["payable"]["copay"] == "32000.00"  # 10% of 320000.00; the deductible was already met
    assert final["payable"]["cap_applied"] is True
    assert final["outcome"]["decision"] == "approved"
    assert final["outcome"]["amount"] == "150000.00"
