"""Compliance before settle, config-driven human gates, and claim deadlines. The gate test runs through the claims graph."""

from datetime import date

from langgraph.types import Command

from app.claims.compliance import REQUIRED_NODES, validate_record
from app.claims.gates import Gates, deadline_status, gate_reasons, load_gates
from app.claims.graph import build_claims_graph, start_claim
from app.claims.store import HumanQueue, Ledger
from helpers import FIXTURES, RecordingFakeChat, script_c1004


def done_audit(nodes=REQUIRED_NODES):
    return [{"node": node, "kind": "node_done"} for node in nodes]


def approved_state(**overrides):
    state = {
        "audit": done_audit(),
        "proposal": {"outcome": "approve", "amount": "3800.00", "reasons": ["L1: covered"]},
        "payable": {"payer_share": "3800.00"},
        "approval": None,
    }
    state.update(overrides)
    return state


def test_a_complete_approval_has_no_compliance_issues():
    assert validate_record(approved_state()) == []


def test_a_missing_stage_blocks_settlement():
    issues = validate_record(approved_state(audit=done_audit(REQUIRED_NODES[:-1])))
    assert any("flag_fraud" in issue for issue in issues)


def test_an_approval_with_a_fraud_flag_is_blocked():
    state = approved_state(proposal={"outcome": "approve", "amount": "1.00", "reasons": ["FRAUD:LLM_SUSPICIOUS"]})
    assert "approved despite a fraud flag" in validate_record(state)


def test_an_amount_above_the_payer_share_is_blocked():
    issues = validate_record(approved_state(payable={"payer_share": "100.00"}))
    assert "approved amount is outside 0 to the payer share" in issues


def test_overturn_on_an_approval_is_refused():
    issues = validate_record(approved_state(approval={"action": "overturn"}))
    assert "overturn is not defined for an approval" in issues


def test_a_proposal_with_no_reasons_is_blocked():
    state = approved_state(proposal={"outcome": "approve", "amount": "1.00", "reasons": []})
    assert "proposal has no reasons" in validate_record(state)


def test_default_gates_leave_a_150000_approval_alone():
    assert gate_reasons({"proposal": {"outcome": "approve", "amount": "150000.00"}}, Gates()) == []


def test_fixture_gates_hold_a_high_value_approval_for_a_person():
    gates = load_gates(FIXTURES / "gates.json")
    state = {"proposal": {"outcome": "approve", "amount": "150000.00"}, "category": "hospitalisation",
             "coverage": {"verdict": "covered"}}
    assert gate_reasons(state, gates) == ["HIGH_VALUE"]


def test_partial_coverage_and_regulated_categories_are_gates_too():
    gates = load_gates(FIXTURES / "gates.json")
    state = {"proposal": {"outcome": "approve", "amount": "10.00"}, "category": "day_care",
             "coverage": {"verdict": "partially_covered"}}
    assert gate_reasons(state, gates) == ["PARTIAL_COVERAGE", "REGULATED_CATEGORY"]


def test_rejections_are_not_gated_again():
    gates = load_gates(FIXTURES / "gates.json")
    assert gate_reasons({"proposal": {"outcome": "reject", "amount": "999999.00"}}, gates) == []


def test_a_gated_approval_pauses_then_settles_after_uphold(policy, claims, tmp_path):
    llm = RecordingFakeChat(responses=script_c1004())
    gates = load_gates(FIXTURES / "gates.json")
    graph = build_claims_graph(llm, policy, Ledger(tmp_path / "ledger"), HumanQueue(tmp_path / "queue"), gates=gates)
    config = start_claim(graph, claims["C-1004"], actor="adjuster-07")
    snapshot = graph.get_state(config)
    assert snapshot.next == ("human_approval",)
    graph.invoke(Command(resume={"action": "uphold", "payload_hash": snapshot.values["proposal"]["hash"]}), config)
    final = graph.get_state(config).values
    assert final["outcome"]["decision"] == "approved"
    assert len(llm.seen) == 4  # the gate adds a pause, not a model call


def test_deadlines_follow_the_acknowledgement_and_resolution_windows():
    received = date(2026, 4, 1)
    assert deadline_status(received, date(2026, 4, 10), acknowledged=False, resolved=False) == "ok"
    assert deadline_status(received, date(2026, 4, 20), acknowledged=False, resolved=False) == "ack_overdue"
    assert deadline_status(received, date(2026, 4, 20), acknowledged=True, resolved=False) == "ok"
    assert deadline_status(received, date(2026, 5, 20), acknowledged=True, resolved=False) == "resolve_overdue"
    assert deadline_status(received, date(2026, 5, 20), acknowledged=False, resolved=True) == "closed"


def test_partial_coverage_review_is_off_by_default():
    assert Gates().review_partial_coverage is False  # gates.json turns it on; the code default stays off (28 Nov)
