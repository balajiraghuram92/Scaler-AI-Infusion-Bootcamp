"""Item 16: a reviewer cannot approve a motor claim that failed the policy check (DESIGN.md section 12, item 16).

CLM-M1014 has a licence that expired before the loss, so the policy check fails: there is no coverage call and no amount.
Rejecting it is allowed (the AI recommends REJECT, so no note is needed). Approving it is refused at the API (400, no
state change) and in the graph (PolicyFailedApprovalError) with the same rule.
"""

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from langgraph.types import Command

from app.domain.motor_route import approval_blocked_by_policy
from app.domain.policy import load_policy
from app.graph.deps import Deps
from app.graph.nodes_review import PolicyFailedApprovalError
from app.main import create_app
from app.store import ClaimRepository
from tests.fakes import FakeDocumentReader
from tests.helpers import (
    FIXTURES,
    POLICY_PATH,
    REVIEWER_ID,
    TEST_TOKEN_SECRET,
    bearer,
    config_for,
    fake_llm,
    make_graph,
    reviewer_config_for,
    scripted_reply,
)

OWNER = "11111111-1111-4111-8111-111111111111"


def motor(claim_id: str) -> dict[str, Any]:
    claims = json.loads((FIXTURES / "motor_claims.json").read_text(encoding="utf-8"))["claims"]
    return next(claim for claim in claims if claim["claim_id"] == claim_id)


def test_the_guard_blocks_approval_only_when_policy_issues_exist() -> None:
    issue = [{"code": "LICENCE_EXPIRED", "clause": "EXC-5", "detail": "expired"}]
    assert approval_blocked_by_policy(issue, "approve") is True
    assert approval_blocked_by_policy(issue, "reject") is False
    assert approval_blocked_by_policy([], "approve") is False


def test_api_refuses_approval_of_a_policy_failed_claim_and_leaves_it_waiting() -> None:
    fx = motor("CLM-M1014")
    app = create_app(
        llm=fake_llm(), policy_path=POLICY_PATH, reader=FakeDocumentReader(fx["reader"]), token_secret=TEST_TOKEN_SECRET
    )
    client = TestClient(app)
    created = client.post("/api/claims", json=fx["claim"], headers=bearer(OWNER))
    assert created.json()["status"] == "awaiting_review"
    claim_id = created.json()["claim_id"]
    review_hash = client.get(f"/api/claims/{claim_id}", headers=bearer(OWNER)).json()["review"]["payload_hash"]
    refused = client.post(
        f"/api/claims/{claim_id}/resume",
        json={"action": "approve", "payload_hash": review_hash},
        headers=bearer(REVIEWER_ID, "reviewer"),
    )
    assert refused.status_code == 400
    assert client.get(f"/api/claims/{claim_id}", headers=bearer(OWNER)).json()["status"] == "awaiting_review"
    rejected = client.post(
        f"/api/claims/{claim_id}/resume",
        json={"action": "reject", "payload_hash": review_hash},
        headers=bearer(REVIEWER_ID, "reviewer"),
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"


def test_graph_refuses_approval_of_a_policy_failed_claim() -> None:
    fx = motor("CLM-M1014")
    deps = Deps(
        llm=fake_llm(),  # the policy check fails first, so no model call is made
        repo=ClaimRepository(":memory:"),
        policies=load_policy(POLICY_PATH),
        reader=FakeDocumentReader(fx["reader"]),
    )
    graph = make_graph(deps)
    deps.repo.create(claim_id=fx["claim_id"], user_id=OWNER, claim=fx["claim"])
    graph.invoke({"claim_id": fx["claim_id"], "claim": fx["claim"]}, config_for(fx))
    pending = graph.get_state(config_for(fx)).values
    assert pending["policy_issues"], "the fixture must fail the policy check"
    approve = Command(resume={"action": "approve", "payload_hash": pending["payload_hash"]})
    with pytest.raises(PolicyFailedApprovalError):
        graph.invoke(approve, reviewer_config_for(fx))

