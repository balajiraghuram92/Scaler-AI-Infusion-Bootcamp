"""HTTP API: tenant isolation, auth headers, intake validation, and the resume gate.

The resume gate: reviewer role required (403), claim owner refused (403), double click (409), wrong payload hash (409).
"""

from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from app.main import create_app
from tests.helpers import (
    POLICY_PATH,
    REVIEWER_ID,
    TEST_TOKEN_SECRET,
    bearer,
    claim_by_id,
    claim_input,
    fake_llm,
    scripted_reply,
)

USER_A = claim_by_id("CLM-1002")["user_id"]
USER_B = claim_by_id("CLM-1003")["user_id"]


def client_for(fixture: dict) -> TestClient:
    app = create_app(llm=fake_llm(scripted_reply(fixture)), policy_path=POLICY_PATH, token_secret=TEST_TOKEN_SECRET)
    return TestClient(app)


def headers(user_id: str) -> dict[str, str]:
    return bearer(user_id)


def reviewer_headers() -> dict[str, str]:
    """A reviewer who owns none of the fixture claims."""
    return bearer(REVIEWER_ID, "reviewer")


def create(client: TestClient, fixture: dict, user_id: str):
    return client.post("/api/claims", json=claim_input(fixture), headers=headers(user_id))


def payload_hash_of(client: TestClient, claim_id: str, user_id: str) -> str:
    """The owner reads the hash that the reviewer must echo back."""
    return client.get(f"/api/claims/{claim_id}", headers=headers(user_id)).json()["review"]["payload_hash"]


def test_user_a_cannot_read_user_b_claim() -> None:
    fx = claim_by_id("CLM-1003")  # owned by user B; fraud flags send it to a reviewer
    client = client_for(fx)
    created = create(client, fx, USER_B)
    assert created.status_code == 201
    assert created.json()["status"] == "awaiting_review"
    claim_id = created.json()["claim_id"]

    assert client.get(f"/api/claims/{claim_id}", headers=headers(USER_A)).status_code == 404
    assert client.get(f"/api/claims/{claim_id}", headers=headers(USER_B)).status_code == 200


def test_non_reviewer_gets_403_on_resume_for_any_claim_id() -> None:
    fx = claim_by_id("CLM-1002")
    client = client_for(fx)
    claim_id = create(client, fx, USER_A).json()["claim_id"]
    body = {"action": "reject", "payload_hash": payload_hash_of(client, claim_id, USER_A)}
    # The role is checked before the claim is looked up, so a non-reviewer cannot tell whether a claim exists.
    assert client.post(f"/api/claims/{claim_id}/resume", json=body, headers=headers(USER_B)).status_code == 403
    assert client.post(f"/api/claims/{uuid4()}/resume", json=body, headers=headers(USER_B)).status_code == 403
    assert client.get(f"/api/claims/{claim_id}", headers=headers(USER_A)).json()["status"] == "awaiting_review"


def test_claim_owner_cannot_resume_own_claim_even_with_the_reviewer_role() -> None:
    fx = claim_by_id("CLM-1002")
    client = client_for(fx)
    claim_id = create(client, fx, USER_A).json()["claim_id"]
    body = {"action": "reject", "payload_hash": payload_hash_of(client, claim_id, USER_A)}
    owner_only = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=headers(USER_A))
    owner_with_role = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=bearer(USER_A, "reviewer"))
    assert owner_only.status_code == 403
    assert owner_with_role.status_code == 403
    # Both refusals happen before any state change: the claim still waits for a real reviewer.
    assert client.get(f"/api/claims/{claim_id}", headers=headers(USER_A)).json()["status"] == "awaiting_review"


def test_reviewer_can_resume_another_users_claim() -> None:
    fx = claim_by_id("CLM-1002")
    client = client_for(fx)
    claim_id = create(client, fx, USER_A).json()["claim_id"]
    body = {
        "action": "reject",
        "note": "wear and tear confirmed",
        "payload_hash": payload_hash_of(client, claim_id, USER_A),
    }
    response = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=reviewer_headers())
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert response.json()["payable"] == "0.00"
    final = client.get(f"/api/claims/{claim_id}", headers=headers(USER_A)).json()
    assert final["status"] == "rejected"
    reviewer_steps = [entry for entry in final["audit"] if entry["step"] == "reviewer_interrupt"]
    assert reviewer_steps[0]["user_id"] == REVIEWER_ID  # the audit names the reviewer, not the owner


def test_reviewer_can_approve_a_flagged_claim_and_the_owner_sees_it() -> None:
    fx = claim_by_id("CLM-1003")  # fraud flags send it to review
    client = client_for(fx)
    claim_id = create(client, fx, USER_B).json()["claim_id"]
    body = {"action": "approve", "payload_hash": payload_hash_of(client, claim_id, USER_B)}
    response = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=reviewer_headers())
    assert response.status_code == 200
    assert response.json()["status"] == "approved"
    assert response.json()["payable"] == "211500.00"
    assert client.get(f"/api/claims/{claim_id}", headers=headers(USER_B)).json()["status"] == "approved"


def test_reviewer_gets_404_for_an_unknown_claim() -> None:
    client = client_for(claim_by_id("CLM-1001"))
    body = {"action": "approve", "payload_hash": "0" * 64}
    assert client.post(f"/api/claims/{uuid4()}/resume", json=body, headers=reviewer_headers()).status_code == 404


def test_double_resume_is_refused_with_409() -> None:
    fx = claim_by_id("CLM-1002")
    client = client_for(fx)
    claim_id = create(client, fx, USER_A).json()["claim_id"]
    body = {"action": "reject", "payload_hash": payload_hash_of(client, claim_id, USER_A)}
    first = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=reviewer_headers())
    second = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=reviewer_headers())
    assert first.status_code == 200
    assert first.json()["status"] == "rejected"
    assert second.status_code == 409


def test_resume_with_wrong_payload_hash_is_409_and_state_is_unchanged() -> None:
    fx = claim_by_id("CLM-1002")
    client = client_for(fx)
    claim_id = create(client, fx, USER_A).json()["claim_id"]
    body = {"action": "approve", "payload_hash": "0" * 64}
    response = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=reviewer_headers())
    assert response.status_code == 409
    assert client.get(f"/api/claims/{claim_id}", headers=headers(USER_A)).json()["status"] == "awaiting_review"

