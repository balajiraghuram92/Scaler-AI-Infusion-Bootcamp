"""Access groups and versions: the store hides what the caller may not see, before any scoring."""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.access import check_groups, parse_access, parse_groups
from app.ingest.indexer import index_documents
from app.retrieval.memory_store import InMemoryChunkStore
from app.schemas import SourceDoc
from tests.fakes import TEST_MODEL

PUBLIC_ONLY = frozenset({"public"})
HR = frozenset({"public", "hr"})


def _index(store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding, doc_id: str, text: str,
           access: list[str], status: str = "active") -> None:
    doc = SourceDoc(
        tenant_id="pinecrest",
        doc_id=doc_id,
        title=doc_id,
        url=f"https://pinecrest.example/help/{doc_id}",
        markdown=f"# {doc_id}\n{text}",
        access=access,
        status=status,
    )
    index_documents(store, embeddings, [doc], TEST_MODEL)


@pytest.fixture
def mixed_store(store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> InMemoryChunkStore:
    _index(store, embeddings, "returns", "Items can be returned within 30 days.", ["public"])
    _index(store, embeddings, "salary-bands", "Band L5 salary range is confidential.", ["hr"])
    _index(store, embeddings, "returns-2024", "Old policy: 10 days for returns.", ["public"], status="archived")
    return store


def test_parse_groups_always_includes_public() -> None:
    assert parse_groups(None) == PUBLIC_ONLY
    assert parse_groups("") == PUBLIC_ONLY
    assert parse_groups(" hr , employees ") == frozenset({"public", "hr", "employees"})


def test_a_document_marked_hr_is_not_public_unless_asked() -> None:
    assert parse_access("hr") == frozenset({"hr"})
    assert parse_access("") == PUBLIC_ONLY


@pytest.mark.parametrize("bad", ["HR", "a b", "x;drop", "-leading"])
def test_parse_groups_rejects_odd_names(bad: str) -> None:
    with pytest.raises(ValueError):
        parse_groups(bad)


def test_an_empty_group_set_is_rejected_by_the_store() -> None:
    with pytest.raises(ValueError):
        check_groups(frozenset())


def test_public_caller_never_lists_hr_chunks(mixed_store: InMemoryChunkStore) -> None:
    doc_ids = {chunk.doc_id for chunk in mixed_store.list_chunks("pinecrest", PUBLIC_ONLY)}
    assert doc_ids == {"returns"}


def test_hr_caller_lists_hr_chunks(mixed_store: InMemoryChunkStore) -> None:
    doc_ids = {chunk.doc_id for chunk in mixed_store.list_chunks("pinecrest", HR)}
    assert doc_ids == {"returns", "salary-bands"}


def test_vector_search_applies_the_same_rule(mixed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    hits = mixed_store.vector_search("pinecrest", embeddings.embed_query("salary band"), 10, PUBLIC_ONLY, TEST_MODEL)
    assert all("salary-bands" != hit.chunk.doc_id for hit in hits)


def test_archived_versions_are_hidden_unless_asked_for(mixed_store: InMemoryChunkStore) -> None:
    default = {chunk.doc_id for chunk in mixed_store.list_chunks("pinecrest", PUBLIC_ONLY)}
    with_archived = {chunk.doc_id for chunk in mixed_store.list_chunks("pinecrest", PUBLIC_ONLY, include_archived=True)}
    assert "returns-2024" not in default
    assert "returns-2024" in with_archived


def test_vectors_from_another_model_are_never_mixed_in(mixed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    hits = mixed_store.vector_search("pinecrest", embeddings.embed_query("returns"), 10, PUBLIC_ONLY, "other-model")
    assert hits == []
