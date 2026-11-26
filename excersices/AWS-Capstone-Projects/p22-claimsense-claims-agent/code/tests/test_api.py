"""HTTP API: tenant isolation, auth headers, intake validation, and the resume gate (double click, wrong hash)."""

from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from app.main import create_app
from tests.helpers import POLICY_PATH, claim_by_id, claim_input, fake_llm, scripted_reply

USER_A = claim_by_id("CLM-1002")["user_id"]
USER_B = claim_by_id("CLM-1003")["user_id"]


def client_for(fixture: dict) -> TestClient:
    app = create_app(llm=fake_llm(scripted_reply(fixture)), policy_path=POLICY_PATH)
    return TestClient(app)


def headers(user_id: str) -> dict[str, str]:
    return {"X-User-Id": user_id}


def create(client: TestClient, fixture: dict, user_id: str):
    return client.post("/api/claims", json=claim_input(fixture), headers=headers(user_id))


def test_user_a_cannot_read_user_b_claim() -> None:
    fx = claim_by_id("CLM-1002")  # belongs to user A and waits for a reviewer
    client = client_for(fx)
    created = create(client, fx, USER_A)
    assert created.status_code == 201
    assert created.json()["status"] == "awaiting_review"
    claim_id = created.json()["claim_id"]

    assert client.get(f"/api/claims/{claim_id}", headers=headers(USER_B)).status_code == 404
    assert client.get(f"/api/claims/{claim_id}", headers=headers(USER_A)).status_code == 200


def test_user_b_cannot_resume_user_a_claim() -> None:
    fx = claim_by_id("CLM-1002")
    client = client_for(fx)
    claim_id = create(client, fx, USER_A).json()["claim_id"]
    payload_hash = client.get(f"/api/claims/{claim_id}", headers=headers(USER_A)).json()["review"]["payload_hash"]
    body = {"action": "reject", "payload_hash": payload_hash}
    assert client.post(f"/api/claims/{claim_id}/resume", json=body, headers=headers(USER_B)).status_code == 404


def test_missing_or_invalid_user_header_is_401() -> None:
    fx = claim_by_id("CLM-1001")
    client = client_for(fx)
    assert client.post("/api/claims", json=claim_input(fx)).status_code == 401
    assert create(client, fx, "not-a-uuid").status_code == 401


def test_body_cannot_set_user_id() -> None:
    fx = claim_by_id("CLM-1001")
    client = client_for(fx)
    body = dict(claim_input(fx), user_id=USER_B)
    response = client.post("/api/claims", json=body, headers=headers(USER_A))
    assert response.status_code == 422


def test_intake_rejects_a_negative_amount() -> None:
    fx = claim_by_id("CLM-1001")
    client = client_for(fx)
    response = client.post("/api/claims", json=dict(claim_input(fx), claimed_amount="-5.00"), headers=headers(USER_A))
    assert response.status_code == 422


def test_clear_approve_returns_auto_approved_with_exact_payable() -> None:
    fx = claim_by_id("CLM-1001")
    client = client_for(fx)
    body = create(client, fx, USER_A).json()
    assert body["status"] == "auto_approved"
    assert body["payable"] == "33300.00"


def test_double_resume_is_refused_with_409() -> None:
    fx = claim_by_id("CLM-1002")
    client = client_for(fx)
    claim_id = create(client, fx, USER_A).json()["claim_id"]
    payload_hash = client.get(f"/api/claims/{claim_id}", headers=headers(USER_A)).json()["review"]["payload_hash"]
    body = {"action": "reject", "payload_hash": payload_hash}
    first = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=headers(USER_A))
    second = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=headers(USER_A))
    assert first.status_code == 200
    assert first.json()["status"] == "rejected"
    assert second.status_code == 409


def test_resume_with_wrong_payload_hash_is_409_and_state_is_unchanged() -> None:
    fx = claim_by_id("CLM-1002")
    client = client_for(fx)
    claim_id = create(client, fx, USER_A).json()["claim_id"]
    body = {"action": "approve", "payload_hash": "0" * 64}
    response = client.post(f"/api/claims/{claim_id}/resume", json=body, headers=headers(USER_A))
    assert response.status_code == 409
    assert client.get(f"/api/claims/{claim_id}", headers=headers(USER_A)).json()["status"] == "awaiting_review"


def test_unknown_claim_is_404() -> None:
    fx = claim_by_id("CLM-1001")
    client = client_for(fx)
    assert client.get(f"/api/claims/{uuid4()}", headers=headers(USER_A)).status_code == 404


def test_health_endpoint_is_ok() -> None:
    client = client_for(claim_by_id("CLM-1001"))
    assert client.get("/api/health").json() == {"status": "ok"}


class BrokenModel(GenericFakeChatModel):
    """Simulates a provider timeout on every call."""

    def _generate(self, *args: Any, **kwargs: Any) -> Any:
        raise TimeoutError("provider timed out at 10.0.0.5")


def test_provider_timeout_returns_503_without_leaking_the_error() -> None:
    fx = claim_by_id("CLM-1001")
    app = create_app(llm=BrokenModel(messages=iter([])), policy_path=POLICY_PATH)
    response = TestClient(app).post("/api/claims", json=claim_input(fx), headers=headers(USER_A))
    assert response.status_code == 503
    assert "10.0.0.5" not in response.text
    assert "timed out" not in response.text
