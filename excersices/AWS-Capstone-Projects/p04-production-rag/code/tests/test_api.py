"""HTTP layer: the tenant header is required; answers carry citations and a string cost."""

from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.api import create_app
from app.retrieval.memory_store import InMemoryChunkStore
from tests.fakes import make_service

QUESTION = "How many days do I have to return an item?"


def _client(store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding, answer: str) -> TestClient:
    service, _, _ = make_service(store, embeddings, answer=lambda _prompt: answer)
    return TestClient(create_app(service))


def test_health_is_ok(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    client = _client(indexed_store, embeddings, "x [S1]")
    assert client.get("/health").json() == {"status": "ok"}


def test_ask_without_tenant_header_is_rejected(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    client = _client(indexed_store, embeddings, "x [S1]")
    assert client.post("/ask", json={"question": QUESTION}).status_code == 400


def test_ask_with_invalid_tenant_header_is_rejected(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    client = _client(indexed_store, embeddings, "x [S1]")
    response = client.post("/ask", json={"question": QUESTION}, headers={"X-Tenant-Id": "Bad Tenant"})
    assert response.status_code == 400


def test_ask_returns_citations_and_a_string_cost(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    client = _client(indexed_store, embeddings, "Returns are accepted within 30 days [S1].")
    response = client.post(
        "/ask",
        json={"question": QUESTION, "top_k": 2},
        headers={"X-Tenant-Id": "pinecrest"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["grounded"] is True
    assert body["citations"][0]["source_label"] == "S1"
    assert isinstance(body["cost_usd"], str)
    assert body["token_source"] == "estimate"


def test_question_length_is_validated(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    client = _client(indexed_store, embeddings, "x [S1]")
    response = client.post("/ask", json={"question": "hi"}, headers={"X-Tenant-Id": "pinecrest"})
    assert response.status_code == 422


def test_every_answer_carries_a_32_character_trace_id(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    client = _client(indexed_store, embeddings, "Returns are accepted within 30 days [S1].")
    body = client.post("/ask", json={"question": QUESTION}, headers={"X-Tenant-Id": "pinecrest"}).json()
    assert len(body["trace_id"]) == 32
    int(body["trace_id"], 16)  # raises if it is not hexadecimal


def test_an_invalid_group_header_is_rejected(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    client = _client(indexed_store, embeddings, "x [S1]")
    response = client.post(
        "/ask", json={"question": QUESTION}, headers={"X-Tenant-Id": "pinecrest", "X-Groups": "HR"}
    )
    assert response.status_code == 400
