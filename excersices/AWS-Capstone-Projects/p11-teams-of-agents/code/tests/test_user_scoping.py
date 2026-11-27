"""Per-user reads filter on user_id: pauses, ledger, review queue and decision records.

Two users, one claim_id. Each user sees and changes only their own rows. These tests fail on the pre-27 Nov code,
where the thread, the ledger and the queue were keyed by claim_id alone.
"""

import pytest
from langgraph.types import Command

from app.claims.graph import build_claims_graph, claim_config, resume_claim, start_claim
from app.claims.store import HumanQueue, Ledger
from app.committee.record import read_record, write_record
from helpers import RecordingFakeChat, script_c1002

OWNER, OTHER = "adjuster-07", "adjuster-08"


def build(llm, policy, tmp_path):
    return build_claims_graph(llm, policy, Ledger(tmp_path / "ledger"), HumanQueue(tmp_path / "queue"))


def test_another_user_cannot_see_a_pending_review(policy, claims, tmp_path):
    graph = build(RecordingFakeChat(responses=script_c1002()), policy, tmp_path)
    start_claim(graph, claims["C-1002"], actor=OWNER)

    assert graph.get_state(claim_config("C-1002", OWNER)).next == ("human_approval",)
    other = graph.get_state(claim_config("C-1002", OTHER))
    assert other.next == ()
    assert other.values == {}


def test_another_user_cannot_resume_the_pause(policy, claims, tmp_path):
    graph = build(RecordingFakeChat(responses=script_c1002()), policy, tmp_path)
    config = start_claim(graph, claims["C-1002"], actor=OWNER)
    payload_hash = graph.get_state(config).values["proposal"]["hash"]

    with pytest.raises(LookupError):
        resume_claim(graph, "C-1002", OTHER, {"action": "uphold", "payload_hash": payload_hash})
    assert graph.get_state(config).next == ("human_approval",)  # still paused for the owner
    assert not (tmp_path / "ledger").exists()


def test_owner_resumes_own_claim_and_only_owner_reads_the_outcome(policy, claims, tmp_path):
    ledger = Ledger(tmp_path / "ledger")
    graph = build(RecordingFakeChat(responses=script_c1002()), policy, tmp_path)
    config = start_claim(graph, claims["C-1002"], actor=OWNER)
    payload_hash = graph.get_state(config).values["proposal"]["hash"]

    resume_claim(graph, "C-1002", OWNER, {"action": "uphold", "payload_hash": payload_hash})

    assert ledger.get(OWNER, "C-1002")["decision"] == "rejected_upheld"
    assert ledger.get(OTHER, "C-1002") is None


def test_ledger_settle_by_another_user_does_not_return_the_first_record(tmp_path):
    ledger = Ledger(tmp_path / "ledger")
    ledger.settle(OWNER, "C-1001", {"amount": "8100.00"})
    other = ledger.settle(OTHER, "C-1001", {"amount": "0.00"})  # must write its own row, not echo OWNER's

    assert other == {"amount": "0.00"}
    assert ledger.get(OWNER, "C-1001") == {"amount": "8100.00"}
    assert ledger.get(OTHER, "C-1001") == {"amount": "0.00"}


def test_queue_read_is_filtered_by_owner(tmp_path):
    queue = HumanQueue(tmp_path / "queue")
    queue.enqueue(OWNER, "C-1002", {"claim_id": "C-1002"})

    assert queue.get(OWNER, "C-1002") == {"claim_id": "C-1002"}
    assert queue.get(OTHER, "C-1002") is None


def test_decision_record_is_readable_only_by_its_requester(tmp_path):
    decision_id = "0" * 32
    write_record(tmp_path, {"decision_id": decision_id, "requested_by": "analyst-01", "final_decision": "PASS"})

    assert read_record(tmp_path, "analyst-01", decision_id)["final_decision"] == "PASS"
    assert read_record(tmp_path, "analyst-02", decision_id) is None
    assert read_record(tmp_path, "analyst-01", "../" + decision_id) is None


@pytest.mark.parametrize("bad_owner", ["../other", "a b", ""])
def test_unsafe_user_id_cannot_become_a_path(tmp_path, bad_owner):
    with pytest.raises(ValueError):
        Ledger(tmp_path / "ledger").get(bad_owner, "C-1001")
