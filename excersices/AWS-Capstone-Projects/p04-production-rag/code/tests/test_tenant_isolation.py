"""Tenant isolation: store calls are always scoped, and no tenant sees another tenant's chunks."""

import inspect
from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.access import PUBLIC
from app.ingest.chunking import chunk_document
from app.ingest.indexer import index_documents
from app.ingest.loader import load_document
from app.retrieval.memory_store import InMemoryChunkStore
from app.retrieval.pgvector_store import ChunkRow, PgVectorChunkStore
from tests.fakes import TEST_MODEL, make_service

PINECREST_DIR = Path(__file__).parent / "fixtures" / "pinecrest"
PUBLIC_ONLY = frozenset({PUBLIC})


@pytest.fixture
def two_tenants(store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> InMemoryChunkStore:
    for tenant in ("pinecrest", "rival"):
        docs = [load_document(path, tenant) for path in sorted(PINECREST_DIR.iterdir())]
        index_documents(store, embeddings, docs, TEST_MODEL)
    return store


@pytest.mark.parametrize("store_class", [InMemoryChunkStore, PgVectorChunkStore])
@pytest.mark.parametrize("method", ["replace_document", "delete_document", "list_chunks", "vector_search"])
def test_tenant_id_and_groups_have_no_default_in_store_methods(store_class: type, method: str) -> None:
    parameters = inspect.signature(getattr(store_class, method)).parameters
    assert parameters["tenant_id"].default is inspect.Parameter.empty
    if "groups" in parameters:
        assert parameters["groups"].default is inspect.Parameter.empty


def test_pgvector_primary_key_is_tenant_and_chunk() -> None:
    keys = {column.name for column in ChunkRow.__table__.primary_key.columns}
    assert keys == {"tenant_id", "chunk_id"}


def test_list_chunks_never_crosses_tenants(two_tenants: InMemoryChunkStore) -> None:
    rival = two_tenants.list_chunks("rival", PUBLIC_ONLY)
    pinecrest = two_tenants.list_chunks("pinecrest", PUBLIC_ONLY)
    assert rival and pinecrest
    assert all(chunk.tenant_id == "rival" for chunk in rival)
    assert {c.chunk_id for c in rival}.isdisjoint({c.chunk_id for c in pinecrest})


def test_vector_search_never_crosses_tenants(two_tenants: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    hits = two_tenants.vector_search("rival", embeddings.embed_query("returns policy"), 500, PUBLIC_ONLY, TEST_MODEL)
    assert hits
    assert all(hit.chunk.tenant_id == "rival" for hit in hits)


def test_unknown_tenant_sees_nothing(two_tenants: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    assert two_tenants.list_chunks("nobody", PUBLIC_ONLY) == []
    assert two_tenants.vector_search("nobody", embeddings.embed_query("x"), 5, PUBLIC_ONLY, TEST_MODEL) == []


def test_replace_rejects_chunk_from_another_tenant(store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    chunks = chunk_document(load_document(PINECREST_DIR / "warranty.md", "pinecrest"))
    vectors = embeddings.embed_documents([chunk.text for chunk in chunks])
    with pytest.raises(ValueError):
        store.replace_document("rival", "warranty", chunks, vectors, TEST_MODEL)


def test_delete_document_only_touches_its_own_tenant(two_tenants: InMemoryChunkStore) -> None:
    before = len(two_tenants.list_chunks("rival", PUBLIC_ONLY))
    removed = two_tenants.delete_document("pinecrest", "warranty")
    assert removed > 0
    assert len(two_tenants.list_chunks("rival", PUBLIC_ONLY)) == before


def test_ask_cites_only_the_callers_tenant(two_tenants: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    service, _, _ = make_service(
        two_tenants, embeddings, answer=lambda _prompt: "Returns are accepted within 30 days [S1]."
    )
    result = service.ask("rival", "How many days do I have to return an item?", top_k=3)
    rival_ids = {chunk.chunk_id for chunk in two_tenants.list_chunks("rival", PUBLIC_ONLY)}
    assert result.grounded
    assert all(citation.chunk_id in rival_ids for citation in result.citations)


def test_empty_tenant_refuses_without_calling_any_model(two_tenants: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    service, answer_llm, rerank_llm = make_service(
        two_tenants, embeddings, answer=lambda _prompt: "should never be used [S1]"
    )
    result = service.ask("brand-new-tenant", "How many days do I have to return an item?")
    assert result.grounded is False
    assert result.citations == []
    assert result.token_source == "none"
    assert answer_llm.seen == []
    assert rerank_llm.seen == []


def test_invalid_tenant_id_is_rejected(two_tenants: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    service, _, _ = make_service(two_tenants, embeddings, answer=lambda _prompt: "x")
    with pytest.raises(ValueError):
        service.ask("Bad Tenant!", "How many days do I have to return an item?")
