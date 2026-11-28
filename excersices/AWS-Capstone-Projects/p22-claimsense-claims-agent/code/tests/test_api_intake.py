"""Intake and read-side API: body validation, auto-approve, 404s, health, and a provider timeout (503).

The resume gate is in test_api.py. Identity and token checks are in test_auth_tokens.py.
"""

from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from app.main import create_app
from tests.helpers import POLICY_PATH, TEST_TOKEN_SECRET, bearer, claim_by_id, claim_input, fake_llm, scripted_reply

USER_A = claim_by_id("CLM-1002")["user_id"]
USER_B = claim_by_id("CLM-1003")["user_id"]


def client_for(fixture: dict) -> TestClient:
    app = create_app(llm=fake_llm(scripted_reply(fixture)), policy_path=POLICY_PATH, token_secret=TEST_TOKEN_SECRET)
    return TestClient(app)


def headers(user_id: str) -> dict[str, str]:
    return bearer(user_id)


def create(client: TestClient, fixture: dict, user_id: str):
    return client.post("/api/claims", json=claim_input(fixture), headers=headers(user_id))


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
    app = create_app(llm=BrokenModel(messages=iter([])), policy_path=POLICY_PATH, token_secret=TEST_TOKEN_SECRET)
    response = TestClient(app).post("/api/claims", json=claim_input(fx), headers=headers(USER_A))
    assert response.status_code == 503
    assert "10.0.0.5" not in response.text
    assert "timed out" not in response.text
