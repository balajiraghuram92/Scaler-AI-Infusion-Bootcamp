"""Server-side groups (S23): the caller's groups come from the authenticated id and the server's roster, never from a
request body. Offline: TestClient on the v1 API with the fake graph. Fictional users and groups only.
"""

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import user_groups_from_env
from app.site.access import groups_for

REVIEW_BODY = {
    "vendor": {
        "vendor_id": "v-cobalt",
        "name": "Cobalt Pay Ltd (fictional)",
        "domain": "cobalt-pay.example.test",
        "service_description": "Fictional card payments",
    },
    "requirements": [{"requirement_id": "L1", "text": "Audit logs are kept for 12 months", "category": "logging"}],
}


def test_groups_come_from_the_roster_for_a_listed_user():
    assert groups_for("asha", {"asha": {"security", "legal"}}) == ["legal", "security"]


def test_an_unlisted_user_gets_no_groups():
    assert groups_for("nobody", {"asha": {"security"}}) == []


def test_a_blank_user_id_is_refused():
    with pytest.raises(ValueError):
        groups_for("   ", {"asha": {"security"}})


def test_the_roster_is_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("VENDOR_USER_GROUPS", "asha=legal,security;ravi=procurement")
    assert user_groups_from_env() == {
        "asha": frozenset({"legal", "security"}),
        "ravi": frozenset({"procurement"}),
    }


def test_a_malformed_roster_entry_fails_fast(monkeypatch):
    monkeypatch.setenv("VENDOR_USER_GROUPS", "asha legal")
    with pytest.raises(ValueError):
        user_groups_from_env()


def test_all_is_the_public_tag_and_cannot_be_granted_as_a_group(monkeypatch):
    monkeypatch.setenv("VENDOR_USER_GROUPS", "asha=all")
    with pytest.raises(ValueError):
        user_groups_from_env()


@pytest.fixture
def client(make_graph, monkeypatch):
    monkeypatch.setenv("VENDOR_USER_GROUPS", "asha=legal,security")
    monkeypatch.setenv("VENDOR_REVIEWER_IDS", "ravi")
    return TestClient(create_app(lambda: make_graph()))


def test_me_derives_groups_from_the_server_roster(client):
    reply = client.get("/me", headers={"X-User-Id": "asha"})
    assert reply.status_code == 200
    assert reply.json() == {"user_id": "asha", "groups": ["legal", "security"], "reviewer": False}


def test_me_gives_the_reviewer_role_from_server_config(client):
    reply = client.get("/me", headers={"X-User-Id": "ravi"})
    assert reply.json()["reviewer"] is True
    assert reply.json()["groups"] == []


def test_me_without_an_identity_is_refused(client):
    assert client.get("/me").status_code == 401


def test_a_request_body_cannot_set_groups(client):
    body = {**REVIEW_BODY, "groups": ["security"]}
    reply = client.post("/reviews", json=body, headers={"X-User-Id": "asha"})
    assert reply.status_code == 422  # extra fields are rejected, so the body never carries a group
