"""API tests (offline): the key check, the health route, and the step-limit mapping to HTTP 503.

The agent is the real graph with a scripted model and the fake repository, so no LLM, database or network is used.
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.agent.graph import build_agent
from app.api import create_app
from app.core.config import Settings

API_KEY = "test-key-not-a-real-secret"
CHAT_BODY = {"message": "How many cable reels are left?"}


def _client(agent) -> TestClient:
    settings = Settings(database_url="postgresql+psycopg://user:pass@localhost:5432/test", api_key=API_KEY)
    return TestClient(create_app(settings=settings, agent=agent))


def test_health_needs_no_key(fake_repo, make_model):
    with _client(build_agent(make_model([]), fake_repo)) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_without_a_key_is_401(fake_repo, make_model):
    with _client(build_agent(make_model([]), fake_repo)) as client:
        response = client.post("/chat", json=CHAT_BODY)

    assert response.status_code == 401


def test_chat_with_a_wrong_key_is_401(fake_repo, make_model):
    with _client(build_agent(make_model([]), fake_repo)) as client:
        response = client.post("/chat", json=CHAT_BODY, headers={"X-API-Key": "wrong-key"})

    assert response.status_code == 401


def test_chat_with_the_right_key_is_200(fake_repo, make_model):
    model = make_model([AIMessage(content="FX-001 has 14 units on hand.")])
    with _client(build_agent(model, fake_repo)) as client:
        response = client.post("/chat", json=CHAT_BODY, headers={"X-API-Key": API_KEY})

    assert response.status_code == 200
    assert response.json() == {"reply": "FX-001 has 14 units on hand.", "tools_called": []}


def test_a_looping_agent_returns_503(fake_repo, make_model):
    looping = [
        AIMessage(content="", tool_calls=[{"name": "check_stock", "args": {"sku": "FX-001"}, "id": f"call_{i}"}])
        for i in range(20)
    ]
    with _client(build_agent(make_model(looping), fake_repo)) as client:
        response = client.post("/chat", json=CHAT_BODY, headers={"X-API-Key": API_KEY})

    assert response.status_code == 503
