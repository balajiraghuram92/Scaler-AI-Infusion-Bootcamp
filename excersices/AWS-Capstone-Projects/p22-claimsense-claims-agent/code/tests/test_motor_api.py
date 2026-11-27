"""API around the new routes: the per-user claims list, the override note on resume, and the motor path over HTTP."""

import json
from typing import Any

from fastapi.testclient import TestClient

from app.main import create_app
from tests.fakes import FakeDocumentReader
from tests.helpers import (
    FIXTURES,
    POLICY_PATH,
    REVIEWER_ID,
    TEST_TOKEN_SECRET,
    bearer,
    claim_by_id,
    claim_input,
    fake_llm,
    scripted_reply,
)

USER_A = claim_by_id("CLM-1002")["user_id"]  # owner of CLM-1001, CLM-1002 and CLM-1004
USER_B = claim_by_id("CLM-1003")["user_id"]  # owner of CLM-1003
REVIEWER = bearer(REVIEWER_ID, "reviewer")


def motor(claim_id: str) -> dict[str, Any]:
    claims = json.loads((FIXTURES / "motor_claims.json").read_text(encoding="utf-8"))["claims"]
    return next(claim for claim in claims if claim["claim_id"] == claim_id)


def owner(user_id: str) -> dict[str, str]:
    return bearer(user_id)


def test_claims_list_returns_only_the_callers_own_claims() -> None:
    fa, fb = claim_by_id("CLM-1001"), claim_by_id("CLM-1003")
    client = TestClient(create_app(llm=fake_llm(scripted_reply(fa), scripted_reply(fb)), policy_path=POLICY_PATH, token_secret=TEST_TOKEN_SECRET))
    a_id = client.post("/api/claims", json=claim_input(fa), headers=owner(USER_A)).json()["claim_id"]
    b_id = client.post("/api/claims", json=claim_input(fb), headers=owner(USER_B)).json()["claim_id"]
    ids_a = [row["claim_id"] for row in client.get("/api/claims", headers=owner(USER_A)).json()]
    ids_b = [row["claim_id"] for row in client.get("/api/claims", headers=owner(USER_B)).json()]
    assert ids_a == [a_id]  # user A never sees user B's claim
    assert ids_b == [b_id]
    assert client.get("/api/claims").status_code == 401


def test_override_without_a_note_is_400_and_the_claim_keeps_waiting() -> None:
    fx = claim_by_id("CLM-1003")  # covered on the documents, so the AI recommends APPROVE; flags send it to review
    client = TestClient(create_app(llm=fake_llm(scripted_reply(fx)), policy_path=POLICY_PATH, token_secret=TEST_TOKEN_SECRET))
    claim_id = client.post("/api/claims", json=claim_input(fx), headers=owner(USER_B)).json()["claim_id"]
    review_hash = client.get(f"/api/claims/{claim_id}", headers=owner(USER_B)).json()["review"]["payload_hash"]
    refused = client.post(
        f"/api/claims/{claim_id}/resume", json={"action": "reject", "payload_hash": review_hash}, headers=REVIEWER
    )
    assert refused.status_code == 400
    assert client.get(f"/api/claims/{claim_id}", headers=owner(USER_B)).json()["status"] == "awaiting_review"
    with_note = {"action": "reject", "note": "suspected staged damage", "payload_hash": review_hash}
    accepted = client.post(f"/api/claims/{claim_id}/resume", json=with_note, headers=REVIEWER)
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "rejected"


def test_owner_id_with_the_reviewer_header_is_refused_on_a_motor_claim() -> None:
    fx = motor("CLM-M1019")  # SIU queue
    client = TestClient(
        create_app(llm=fake_llm(scripted_reply(fx)), policy_path=POLICY_PATH, reader=FakeDocumentReader(fx["reader"]), token_secret=TEST_TOKEN_SECRET)
    )
    created = client.post("/api/claims", json=fx["claim"], headers=owner(fx["user_id"]))
    assert created.status_code == 201
    assert created.json()["status"] == "awaiting_review"
    claim_id = created.json()["claim_id"]
    review = client.get(f"/api/claims/{claim_id}", headers=owner(fx["user_id"])).json()["review"]
    assert review["queue"] == "SIU_INVESTIGATION"
    own_role = bearer(fx["user_id"], "reviewer")
    body = {"action": "approve", "payload_hash": review["payload_hash"]}
    assert client.post(f"/api/claims/{claim_id}/resume", json=body, headers=own_role).status_code == 403
    assert client.get(f"/api/claims/{claim_id}", headers=owner(fx["user_id"])).json()["status"] == "awaiting_review"


def test_auto_approved_motor_claim_shows_its_letter_on_the_detail() -> None:
    fx = motor("CLM-M1001")
    client = TestClient(
        create_app(llm=fake_llm(scripted_reply(fx)), policy_path=POLICY_PATH, reader=FakeDocumentReader(fx["reader"]), token_secret=TEST_TOKEN_SECRET)
    )
    created = client.post("/api/claims", json=fx["claim"], headers=owner(fx["user_id"]))
    assert created.json()["status"] == "auto_approved"
    detail = client.get(f"/api/claims/{created.json()['claim_id']}", headers=owner(fx["user_id"])).json()
    assert "Rs. 12,050.00" in detail["letter"]


def test_motor_claim_without_a_configured_reader_is_refused_with_422() -> None:
    fx = motor("CLM-M1001")
    client = TestClient(create_app(llm=fake_llm(), policy_path=POLICY_PATH, token_secret=TEST_TOKEN_SECRET))  # no reader passed
    response = client.post("/api/claims", json=fx["claim"], headers=owner(fx["user_id"]))
    assert response.status_code == 422
