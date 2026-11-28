"""Owner filtering through the claims graph: Ledger.get and HumanQueue.get are called after real runs (settle and
escalate nodes write them), not on hand-made files. Two users, one claim_id, same store folders."""

from app.claims.graph import build_claims_graph, start_claim
from app.claims.store import HumanQueue, Ledger
from helpers import RecordingFakeChat, script_c1001, script_c1004

OWNER, OTHER = "adjuster-07", "adjuster-08"


def build(llm, policy, tmp_path):
    ledger, queue = Ledger(tmp_path / "ledger"), HumanQueue(tmp_path / "queue")
    return build_claims_graph(llm, policy, ledger, queue), ledger, queue


def test_settled_ledger_row_is_visible_only_to_the_user_who_ran_the_claim(policy, claims, tmp_path):
    graph, ledger, _ = build(RecordingFakeChat(responses=script_c1004()), policy, tmp_path)
    start_claim(graph, claims["C-1004"], actor=OWNER)

    assert ledger.get(OWNER, "C-1004")["settled_by"] == OWNER
    assert ledger.get(OTHER, "C-1004") is None


def test_escalated_queue_item_is_visible_only_to_the_user_who_ran_the_claim(policy, claims, tmp_path):
    # extractor replies are not JSON on every attempt, so the run escalates into the human queue
    llm = RecordingFakeChat(responses=[script_c1001()[0], "not json", "not json", "not json"])
    graph, ledger, queue = build(llm, policy, tmp_path)
    start_claim(graph, claims["C-1001"], actor=OWNER)

    item = queue.get(OWNER, "C-1001")
    assert item["claim_id"] == "C-1001"
    assert item["escalation"]["node"] == "extract"
    assert queue.get(OTHER, "C-1001") is None
    assert ledger.get(OWNER, "C-1001") is None  # an escalated claim never reaches the ledger


def test_second_user_run_does_not_touch_the_first_users_queue_item(policy, claims, tmp_path):
    bad = [script_c1001()[0], "not json", "not json", "not json"]
    graph, _, queue = build(RecordingFakeChat(responses=bad), policy, tmp_path)
    start_claim(graph, claims["C-1001"], actor=OWNER)
    owner_before = queue.get(OWNER, "C-1001")

    graph_other, _, _ = build(RecordingFakeChat(responses=bad), policy, tmp_path)
    start_claim(graph_other, claims["C-1001"], actor=OTHER)

    assert queue.get(OWNER, "C-1001") == owner_before
    assert queue.get(OTHER, "C-1001")["claim_id"] == "C-1001"
