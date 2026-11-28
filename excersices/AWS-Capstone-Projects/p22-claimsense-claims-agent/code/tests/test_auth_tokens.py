"""Signed bearer tokens: a verified token is the only source of user id and role (DESIGN.md section 12, item 15).

Covers the forged role header (ignored), a forged user id header (ignored), expired, tampered, wrong secret, missing and
malformed tokens, and fail-fast secret config. The API tests use the real routes, with the fixture claims.
"""

import base64
import json
import time
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.auth import CLAIMANT_ROLE, issue_token, verify_token
from app.main import create_app
from tests.helpers import (
    POLICY_PATH,
    TEST_TOKEN_SECRET,
    bearer,
    claim_by_id,
    claim_input,
    fake_llm,
    scripted_reply,
)

USER_A = claim_by_id("CLM-1002")["user_id"]
USER_B = claim_by_id("CLM-1003")["user_id"]


def app_for(fixture: dict, secret: str = TEST_TOKEN_SECRET):
    return create_app(llm=fake_llm(scripted_reply(fixture)), policy_path=POLICY_PATH, token_secret=secret)


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def test_a_valid_token_yields_the_user_and_role() -> None:
    token = issue_token(TEST_TOKEN_SECRET, UUID(USER_A), "reviewer")
    identity = verify_token(TEST_TOKEN_SECRET, token)
    assert identity.user_id == UUID(USER_A)
    assert identity.role == "reviewer"


def test_expired_token_is_401() -> None:
    token = issue_token(TEST_TOKEN_SECRET, UUID(USER_A), ttl_seconds=-5)
    with pytest.raises(HTTPException) as refused:
        verify_token(TEST_TOKEN_SECRET, token, now=time.time())
    assert refused.value.status_code == 401


def test_tampered_payload_is_401_even_with_a_reviewer_role() -> None:
    """Keep the claimant's signature, swap the payload for a reviewer role: the signature no longer matches."""
    fx = claim_by_id("CLM-1002")
    client = TestClient(app_for(fx))
    token = issue_token(TEST_TOKEN_SECRET, UUID(USER_A), CLAIMANT_ROLE)
    _body, signature = token.split(".")
    forged = b64(json.dumps({"sub": USER_A, "role": "reviewer", "exp": int(time.time()) + 999}).encode())
    response = client.get("/api/claims", headers={"Authorization": f"Bearer {forged}.{signature}"})
    assert response.status_code == 401


def test_token_signed_with_another_secret_is_401() -> None:
    token = issue_token("another-secret-that-is-long-enough-0123456", UUID(USER_A))
    client = TestClient(app_for(claim_by_id("CLM-1002")))
    assert client.get("/api/claims", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_missing_and_malformed_tokens_are_401() -> None:
    client = TestClient(app_for(claim_by_id("CLM-1002")))
    assert client.get("/api/claims").status_code == 401
    assert client.get("/api/claims", headers={"Authorization": "Basic abc"}).status_code == 401
    assert client.get("/api/claims", headers={"Authorization": "Bearer a.b.c"}).status_code == 401


def test_forged_role_header_is_ignored() -> None:
    """A claimant token with X-User-Roles: reviewer is still a claimant: the resume is refused with 403."""
    fx = claim_by_id("CLM-1002")
    client = TestClient(app_for(fx))
    claim_id = client.post("/api/claims", json=claim_input(fx), headers=bearer(USER_A)).json()["claim_id"]
    review_hash = client.get(f"/api/claims/{claim_id}", headers=bearer(USER_A)).json()["review"]["payload_hash"]
    forged = {**bearer(USER_B), "X-User-Roles": "reviewer"}
    body = {"action": "reject", "payload_hash": review_hash}
    assert client.post(f"/api/claims/{claim_id}/resume", json=body, headers=forged).status_code == 403
    assert client.get(f"/api/claims/{claim_id}", headers=bearer(USER_A)).json()["status"] == "awaiting_review"


def test_forged_user_id_header_is_ignored() -> None:
    """The user id is the token's sub. An X-User-Id header naming user B does not move user A into B's list."""
    fx = claim_by_id("CLM-1002")
    client = TestClient(app_for(fx))
    client.post("/api/claims", json=claim_input(fx), headers=bearer(USER_A))
    listed = client.get("/api/claims", headers={**bearer(USER_A), "X-User-Id": USER_B}).json()
    assert len(listed) == 1


def test_secret_must_be_set_and_long_enough() -> None:
    with pytest.raises(ValueError, match="CLAIMSENSE_TOKEN_SECRET is not set"):
        create_app(llm=fake_llm(), policy_path=POLICY_PATH, db_path=":memory:", token_secret="")
    with pytest.raises(ValueError, match="at least 32 characters"):
        create_app(llm=fake_llm(), policy_path=POLICY_PATH, db_path=":memory:", token_secret="short")
