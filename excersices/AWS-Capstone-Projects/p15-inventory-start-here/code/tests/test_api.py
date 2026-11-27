"""API tests (offline): the key check, health, chat logging, the error mapping, and one-SKU lookup.

The agent is the real graph with a scripted model and the fake repository, so no LLM, database or network is used.
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.agent.graph import build_agent
from app.api import create_app
from app.core.config import Settings

API_KEY = "test-key-not-a-real-secret"
CHAT_BODY = {"message": "How many SKU002 are left?"}
KEY_HEADER = {"X-API-Key": API_KEY}


def _client(agent, repo, raise_errors: bool = True) -> TestClient:
    settings = Settings(database_url="postgresql+psycopg://user:pass@localhost:5432/test", api_key=API_KEY)
    return TestClient(create_app(settings=settings, agent=agent, repo=repo), raise_server_exceptions=raise_errors)


class BrokenRepo:
    """A database outage. The host name must not reach the browser."""

    def get_stock_level(self, sku: str):
        raise RuntimeError("connection refused to db.internal:5432")

    def list_stock_levels(self):
        raise RuntimeError("connection refused to db.internal:5432")

    def log_chat(self, message, reply, tools_called):
        raise RuntimeError("connection refused to db.internal:5432")


class ExplodingAgent:
    """A provider failure. Its text must not reach the browser."""

    async def ainvoke(self, *args, **kwargs):
        raise RuntimeError("provider rejected key sk-test-secret-value")


def test_health_needs_no_key(fake_repo, make_model):
    with _client(build_agent(make_model([]), fake_repo), fake_repo) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_without_a_key_is_401(fake_repo, make_model):
    with _client(build_agent(make_model([]), fake_repo), fake_repo) as client:
        response = client.post("/chat", json=CHAT_BODY)

    assert response.status_code == 401


def test_chat_with_a_wrong_key_is_401(fake_repo, make_model):
    with _client(build_agent(make_model([]), fake_repo), fake_repo) as client:
        response = client.post("/chat", json=CHAT_BODY, headers={"X-API-Key": "wrong-key"})

    assert response.status_code == 401


def test_chat_with_the_right_key_is_200_and_logged(fake_repo, make_model):
    model = make_model([AIMessage(content="SKU002 has 40 units on hand.")])
    with _client(build_agent(model, fake_repo), fake_repo) as client:
        response = client.post("/chat", json=CHAT_BODY, headers=KEY_HEADER)

    assert response.status_code == 200
    assert response.json() == {"reply": "SKU002 has 40 units on hand.", "tools_called": []}
    assert fake_repo.chats == [(CHAT_BODY["message"], "SKU002 has 40 units on hand.", [])]


def test_a_looping_agent_returns_503(fake_repo, make_model):
    looping = [
        AIMessage(content="", tool_calls=[{"name": "check_stock", "args": {"sku": "SKU002"}, "id": f"call_{i}"}])
        for i in range(20)
    ]
    with _client(build_agent(make_model(looping), fake_repo), fake_repo) as client:
        response = client.post("/chat", json=CHAT_BODY, headers=KEY_HEADER)

    assert response.status_code == 503


def test_a_provider_failure_is_a_generic_500_with_no_internals(fake_repo):
    with _client(ExplodingAgent(), fake_repo, raise_errors=False) as client:
        response = client.post("/chat", json=CHAT_BODY, headers=KEY_HEADER)

    assert response.status_code == 500
    assert response.json() == {"detail": "internal error; the details are in the server log"}
    assert "sk-test-secret-value" not in response.text


def test_inventory_lookup_returns_one_sku_with_the_key(fake_repo, make_model):
    with _client(build_agent(make_model([]), fake_repo), fake_repo) as client:
        response = client.get("/inventory/SKU002", headers=KEY_HEADER)

    assert response.status_code == 200
    assert response.json()["on_hand"] == 40
    assert response.json()["reorder_point"] == "55.0"


def test_inventory_lookup_without_a_key_is_401_and_unknown_sku_is_404(fake_repo, make_model):
    with _client(build_agent(make_model([]), fake_repo), fake_repo) as client:
        no_key = client.get("/inventory/SKU002")
        unknown = client.get("/inventory/NOPE-9", headers=KEY_HEADER)

    assert no_key.status_code == 401
    assert unknown.status_code == 404


def test_a_database_outage_on_lookup_is_503_without_the_host(fake_repo, make_model):
    with _client(build_agent(make_model([]), BrokenRepo()), BrokenRepo()) as client:
        response = client.get("/inventory/SKU002", headers=KEY_HEADER)

    assert response.status_code == 503
    assert "db.internal" not in response.text


def test_a_repeated_send_logs_two_turns_and_moves_no_stock(fake_repo, make_model):
    model = make_model([AIMessage(content="First answer."), AIMessage(content="Second answer.")])
    before = fake_repo.snapshot()
    with _client(build_agent(model, fake_repo), fake_repo) as client:
        first = client.post("/chat", json=CHAT_BODY, headers=KEY_HEADER)
        second = client.post("/chat", json=CHAT_BODY, headers=KEY_HEADER)

    assert first.status_code == 200 and second.status_code == 200
    assert len(fake_repo.chats) == 2  # both turns are logged, and each is a read plus one log row
    assert fake_repo.snapshot() == before


def test_a_failed_chat_log_write_is_a_500_not_a_silent_loss(fake_repo, make_model):
    def failing_log(message, reply, tools_called):
        raise RuntimeError("could not write to db.internal:5432")

    fake_repo.log_chat = failing_log
    model = make_model([AIMessage(content="SKU002 has 40 units on hand.")])
    with _client(build_agent(model, fake_repo), fake_repo, raise_errors=False) as client:
        response = client.post("/chat", json=CHAT_BODY, headers=KEY_HEADER)

    assert response.status_code == 500
    assert "db.internal" not in response.text
