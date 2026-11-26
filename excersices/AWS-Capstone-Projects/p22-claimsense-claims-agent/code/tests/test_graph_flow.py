"""Graph flow: each fixture claim takes its expected path, and no rejection finishes without a reviewer."""

import json

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.graph.nodes_review import OwnerReviewError, PayloadMismatchError
from tests.helpers import (
    claim_by_id,
    config_for,
    fake_llm,
    make_deps,
    make_graph,
    reviewer_config_for,
    scripted_reply,
    start_claim,
)

FIXTURE_IDS = ["CLM-1001", "CLM-1002", "CLM-1003", "CLM-1004"]


def snapshot_values(graph, fixture: dict) -> dict:
    return graph.get_state(config_for(fixture)).values


@pytest.mark.parametrize("claim_id", FIXTURE_IDS)
def test_fixture_claim_takes_its_expected_path(claim_id: str) -> None:
    fx = claim_by_id(claim_id)
    deps = make_deps(fake_llm(scripted_reply(fx)))
    graph = make_graph(deps)
    result = start_claim(graph, deps, fx)
    values = snapshot_values(graph, fx)
    expected = fx["expected"]
    assert values["verdict"]["verdict"] == expected["verdict"]
    assert values["decision"] == expected["decision"]
    assert values["payable"] == expected["payable"]
    assert values["excluded_total"] == expected["excluded_total"]
    assert values["fraud_flags"] == expected["fraud_flags"]
    if expected["decision"] == "auto_approve":
        assert "__interrupt__" not in result
        assert deps.repo.get_for_user(claim_id, fx["user_id"])["status"] == "auto_approved"
    else:
        assert "__interrupt__" in result


def test_clear_approve_audit_has_one_entry_per_node() -> None:
    fx = claim_by_id("CLM-1001")
    deps = make_deps(fake_llm(scripted_reply(fx)))
    graph = make_graph(deps)
    start_claim(graph, deps, fx)
    steps = [entry["step"] for entry in snapshot_values(graph, fx)["audit"]]
    assert steps == [
        "intake", "extract_documents", "retrieve_clauses", "coverage_check",
        "check_citations", "calculate_payable", "check_fraud", "decide", "finish",
    ]


def test_rejection_cannot_finish_without_reviewer_resume() -> None:
    fx = claim_by_id("CLM-1002")
    deps = make_deps(fake_llm(scripted_reply(fx)))
    graph = make_graph(deps)
    start_claim(graph, deps, fx)
    snapshot = graph.get_state(config_for(fx))
    assert snapshot.next == ("reviewer_interrupt",)
    row = deps.repo.get_for_user(fx["claim_id"], fx["user_id"])
    assert row["status"] == "processing"  # never reached finish
    assert row["payable"] is None


def test_reviewer_resume_finishes_the_rejection() -> None:
    fx = claim_by_id("CLM-1002")
    deps = make_deps(fake_llm(scripted_reply(fx)))
    graph = make_graph(deps)
    start_claim(graph, deps, fx)
    payload_hash = snapshot_values(graph, fx)["payload_hash"]
    graph.invoke(Command(resume={"action": "reject", "note": "confirmed", "payload_hash": payload_hash}), reviewer_config_for(fx))
    row = deps.repo.get_for_user(fx["claim_id"], fx["user_id"])
    assert row["status"] == "rejected"
    assert row["payable"] == "0.00"
    assert graph.get_state(config_for(fx)).next == ()


def test_resume_with_wrong_payload_hash_is_refused() -> None:
    fx = claim_by_id("CLM-1002")
    deps = make_deps(fake_llm(scripted_reply(fx)))
    graph = make_graph(deps)
    start_claim(graph, deps, fx)
    with pytest.raises(PayloadMismatchError):
        graph.invoke(Command(resume={"action": "approve", "payload_hash": "0" * 64}), reviewer_config_for(fx))
    assert deps.repo.get_for_user(fx["claim_id"], fx["user_id"])["status"] == "processing"


def test_resume_works_on_a_new_graph_built_over_the_same_checkpointer() -> None:
    # Simulated restart: a new graph object reads the saved checkpoint. A real restart needs Postgres.
    fx = claim_by_id("CLM-1002")
    deps = make_deps(fake_llm(scripted_reply(fx)))
    saver = InMemorySaver()
    start_claim(make_graph(deps, saver), deps, fx)
    fresh_graph = make_graph(deps, saver)
    payload_hash = snapshot_values(fresh_graph, fx)["payload_hash"]
    fresh_graph.invoke(Command(resume={"action": "reject", "payload_hash": payload_hash}), reviewer_config_for(fx))
    assert deps.repo.get_for_user(fx["claim_id"], fx["user_id"])["status"] == "rejected"


def test_bad_json_twice_routes_to_review() -> None:
    fx = claim_by_id("CLM-1001")
    deps = make_deps(fake_llm("not json", "still not json"))
    graph = make_graph(deps)
    result = start_claim(graph, deps, fx)
    values = snapshot_values(graph, fx)
    assert values["verdict"]["verdict"] == "unclear"
    assert values["decision"] == "review"
    assert "__interrupt__" in result


def test_bad_json_then_good_json_is_used() -> None:
    fx = claim_by_id("CLM-1001")
    deps = make_deps(fake_llm("not json", scripted_reply(fx)))
    graph = make_graph(deps)
    start_claim(graph, deps, fx)
    assert snapshot_values(graph, fx)["decision"] == "auto_approve"


def test_uncited_or_unretrieved_clause_routes_to_review() -> None:
    fx = claim_by_id("CLM-1001")
    reply = json.dumps({"verdict": "covered", "clause_ids": ["C-5.2"], "reason": "made up"})
    deps = make_deps(fake_llm(reply))
    graph = make_graph(deps)
    start_claim(graph, deps, fx)
    values = snapshot_values(graph, fx)
    assert values["verdict"]["verdict"] == "unclear"
    assert values["decision"] == "review"
    assert any(entry["step"] == "check_citations" and "rejected" in entry["summary"] for entry in values["audit"])


def test_claim_owner_cannot_resume_own_rejection_at_graph_level() -> None:
    # The API refuses the owner first. The graph refuses too, so no direct caller can approve their own claim.
    fx = claim_by_id("CLM-1002")
    deps = make_deps(fake_llm(scripted_reply(fx)))
    graph = make_graph(deps)
    start_claim(graph, deps, fx)
    payload_hash = snapshot_values(graph, fx)["payload_hash"]
    with pytest.raises(OwnerReviewError):
        graph.invoke(Command(resume={"action": "approve", "payload_hash": payload_hash}), config_for(fx))
    assert deps.repo.get_for_user(fx["claim_id"], fx["user_id"])["status"] == "processing"


def test_unknown_policy_is_refused_at_intake() -> None:
    fx = dict(claim_by_id("CLM-1001"), policy_id="MP-9999")
    deps = make_deps(fake_llm(scripted_reply(fx)))
    with pytest.raises(ValueError):
        start_claim(make_graph(deps), deps, fx)
