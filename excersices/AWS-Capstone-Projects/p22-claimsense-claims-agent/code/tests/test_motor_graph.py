"""The motor path through the graph, with a fake reader and a fake model: clean approve, SIU queue, failed policy check.

Each test would fail if the motor nodes were not wired into build.py (the audit steps show which nodes ran).
"""

import json

import pytest
from langgraph.types import Command

from app.domain.decision import decision_hash
from app.domain.policy import load_policy
from app.graph.deps import Deps
from app.graph.nodes_review import OwnerReviewError
from app.store import ClaimRepository
from tests.fakes import FakeDocumentReader
from tests.helpers import FIXTURES, POLICY_PATH, config_for, fake_llm, make_graph, reviewer_config_for, scripted_reply


def motor(claim_id: str) -> dict:
    claims = json.loads((FIXTURES / "motor_claims.json").read_text(encoding="utf-8"))["claims"]
    return next(claim for claim in claims if claim["claim_id"] == claim_id)


def motor_deps(fx: dict, llm=None) -> Deps:
    return Deps(
        llm=llm if llm is not None else fake_llm(scripted_reply(fx)),
        repo=ClaimRepository(":memory:"),
        policies=load_policy(POLICY_PATH),
        reader=FakeDocumentReader(fx["reader"]),
    )


def start(graph, deps: Deps, fx: dict) -> dict:
    deps.repo.create(claim_id=fx["claim_id"], user_id=fx["user_id"], claim=fx["claim"])
    return graph.invoke({"claim_id": fx["claim_id"], "claim": fx["claim"]}, config_for(fx))


def state_of(graph, fx: dict) -> dict:
    return graph.get_state(config_for(fx)).values


def test_clean_motor_claim_is_auto_approved_for_12050() -> None:
    fx = motor("CLM-M1001")
    deps = motor_deps(fx)
    graph = make_graph(deps)
    result = start(graph, deps, fx)
    values = state_of(graph, fx)
    expected = fx["expected"]
    assert "__interrupt__" not in result
    assert values["queue"] == expected["queue"]
    assert values["decision"] == expected["decision"]
    assert values["fraud_score"] == expected["fraud_score"]
    assert values["payable"] == expected["payable"]  # the site's CLM-1001 figure, exact to the paisa
    assert deps.repo.get_for_user(fx["claim_id"], fx["user_id"])["status"] == "auto_approved"
    assert "Rs. 12,050.00" in values["letter"]


def test_clean_motor_claim_runs_every_motor_node_in_order() -> None:
    fx = motor("CLM-M1001")
    deps = motor_deps(fx)
    graph = make_graph(deps)
    start(graph, deps, fx)
    steps = [entry["step"] for entry in state_of(graph, fx)["audit"]]
    assert steps == [
        "intake", "motor_extract", "motor_policy_check", "retrieve_clauses", "coverage_check",
        "check_citations", "motor_assess", "motor_fraud", "motor_route", "finish",
    ]


def test_scored_siu_claim_waits_in_the_siu_queue_and_a_reviewer_can_finish_it() -> None:
    fx = motor("CLM-M1019")
    deps = motor_deps(fx)
    graph = make_graph(deps)
    result = start(graph, deps, fx)
    values = state_of(graph, fx)
    assert "__interrupt__" in result
    assert values["queue"] == "SIU_INVESTIGATION"
    assert values["fraud_score"] == fx["expected"]["fraud_score"] == 70  # 25 + 20 + 25
    assert values["fraud_flags"] == ["DOCUMENT_INCONSISTENCY", "SURVEYOR_DOUBTS_CAUSE", "WATCHLIST_GARAGE"]
    assert values["ai_recommendation"] == "APPROVE"
    graph.invoke(
        Command(resume={"action": "approve", "payload_hash": values["payload_hash"]}), reviewer_config_for(fx)
    )
    assert deps.repo.get_for_user(fx["claim_id"], fx["user_id"])["status"] == "approved"


def test_owner_cannot_resume_own_motor_claim_in_the_graph() -> None:
    fx = motor("CLM-M1019")
    deps = motor_deps(fx)
    graph = make_graph(deps)
    start(graph, deps, fx)
    payload_hash = state_of(graph, fx)["payload_hash"]
    with pytest.raises(OwnerReviewError):
        graph.invoke(Command(resume={"action": "approve", "payload_hash": payload_hash}), config_for(fx))
    assert deps.repo.get_for_user(fx["claim_id"], fx["user_id"])["status"] == "processing"


def test_failed_policy_check_skips_coverage_and_the_amount() -> None:
    fx = motor("CLM-M1014")
    deps = motor_deps(fx, llm=fake_llm())  # no scripted reply: any model call would raise, so none may happen
    graph = make_graph(deps)
    result = start(graph, deps, fx)
    values = state_of(graph, fx)
    steps = [entry["step"] for entry in values["audit"]]
    assert "__interrupt__" in result
    assert [issue["code"] for issue in values["policy_issues"]] == ["LICENCE_EXPIRED"]
    assert values["ai_recommendation"] == "REJECT"
    assert values["queue"] == "ADJUSTER_REVIEW"
    assert values["payable"] == "0.00"
    assert "coverage_check" not in steps and "motor_assess" not in steps


def test_motor_claim_without_a_reader_fails_fast() -> None:
    fx = motor("CLM-M1001")
    deps = Deps(llm=fake_llm(), repo=ClaimRepository(":memory:"), policies=load_policy(POLICY_PATH))
    with pytest.raises(ValueError, match="no document reader"):
        start(make_graph(deps), deps, fx)


def test_payload_hash_binds_the_queue() -> None:
    base = dict(claim_id="CLM-X", decision="review", payable="12050.00", fraud_flags=[], clause_ids=["C-1.1"])
    assert decision_hash(**base, queue="SIU_INVESTIGATION") != decision_hash(**base, queue="ADJUSTER_REVIEW")
