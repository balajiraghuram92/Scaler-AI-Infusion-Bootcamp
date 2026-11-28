"""A rejection cannot finish without the human approval resume. Approval must match the proposal hash."""

import pytest
from langgraph.types import Command

from app.claims.graph import build_claims_graph, start_claim
from app.claims.store import HumanQueue, Ledger
from helpers import RecordingFakeChat, script_c1002, script_c1003


def build(llm, policy, tmp_path):
    return build_claims_graph(llm, policy, Ledger(tmp_path / "ledger"), HumanQueue(tmp_path / "queue"))


@pytest.mark.parametrize(("claim_id", "script"), [("C-1002", script_c1002), ("C-1003", script_c1003)])
def test_rejection_pauses_and_cannot_settle_without_resume(claim_id, script, policy, claims, tmp_path):
    llm = RecordingFakeChat(responses=script())
    graph = build(llm, policy, tmp_path)
    config = start_claim(graph, claims[claim_id], actor="adjuster-07")

    paused = graph.get_state(config)
    assert paused.next == ("human_approval",)
    assert "outcome" not in paused.values
    assert not (tmp_path / "ledger").exists()

    graph.invoke(
        Command(resume={"action": "uphold", "payload_hash": paused.values["proposal"]["hash"], "note": "agreed"}),
        config,
    )
    final = graph.get_state(config)
    assert final.next == ()
    assert final.values["outcome"]["decision"] == "rejected_upheld"
    assert final.values["outcome"]["amount"] == "0.00"
    assert final.values["approval"]["reviewer"] == "adjuster-07"
    assert (tmp_path / "ledger" / "adjuster-07" / f"{claim_id}.json").exists()


def test_overturn_settles_the_computed_amount(policy, claims, tmp_path):
    llm = RecordingFakeChat(responses=script_c1003())
    graph = build(llm, policy, tmp_path)
    config = start_claim(graph, claims["C-1003"], actor="adjuster-07")
    payload_hash = graph.get_state(config).values["proposal"]["hash"]

    graph.invoke(Command(resume={"action": "overturn", "payload_hash": payload_hash}), config)

    final = graph.get_state(config).values
    assert final["outcome"]["decision"] == "approved_on_review"
    assert final["outcome"]["amount"] == "18000.00"  # 25000 - 5000 deductible = 20000; 10% co-pay; 18000


def test_wrong_payload_hash_escalates_instead_of_settling(policy, claims, tmp_path):
    llm = RecordingFakeChat(responses=script_c1002())
    graph = build(llm, policy, tmp_path)
    config = start_claim(graph, claims["C-1002"], actor="adjuster-07")

    graph.invoke(Command(resume={"action": "overturn", "payload_hash": "0" * 64}), config)

    final = graph.get_state(config)
    assert final.next == ()
    assert final.values["status"] == "escalated"
    assert "outcome" not in final.values
    assert (tmp_path / "queue" / "adjuster-07" / "C-1002.json").exists()
    assert not (tmp_path / "ledger").exists()


def test_double_settle_writes_one_record(tmp_path):
    ledger = Ledger(tmp_path / "ledger")
    first = ledger.settle("adjuster-07", "C-1001", {"amount": "8100.00"})
    second = ledger.settle("adjuster-07", "C-1001", {"amount": "999.00"})  # a double click must not overwrite
    assert first == second == {"amount": "8100.00"}
    assert len(list((tmp_path / "ledger" / "adjuster-07").glob("*.json"))) == 1


def test_unsafe_claim_id_cannot_become_a_path(tmp_path):
    with pytest.raises(ValueError):
        Ledger(tmp_path / "ledger").settle("adjuster-07", "../escape", {"amount": "1.00"})
