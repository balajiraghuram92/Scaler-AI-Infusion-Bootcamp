"""Locally scoped pytest fixtures for offline doc_rag tests (InMemoryChunkStore only)."""

import pytest

from bots.doc_rag.ingest import DATA_DIR, index_documents, load_directory
from bots.doc_rag.reranker import LLMReranker
from bots.doc_rag.retrieval import InMemoryChunkStore
from bots.doc_rag.service import RagService, SemanticCache
from tests.doc_rag.fakes import DeterministicFakeEmbeddings, ScriptedRagLLM


@pytest.fixture
def chunk_store() -> InMemoryChunkStore:
    return InMemoryChunkStore(dim=768)


@pytest.fixture
def fake_embeddings() -> DeterministicFakeEmbeddings:
    return DeterministicFakeEmbeddings(dim=768)


@pytest.fixture
def scripted_llm() -> ScriptedRagLLM:
    return ScriptedRagLLM(
        rules=[
            ("Rank the candidate sources", '{"order": ["S1", "S2", "S3"]}'),
            ("using only the provided sources", "Returns are accepted within 30 days [S1]."),
        ]
    )


@pytest.fixture
def rag_service(
    chunk_store: InMemoryChunkStore,
    fake_embeddings: DeterministicFakeEmbeddings,
    scripted_llm: ScriptedRagLLM,
) -> RagService:
    docs = load_directory(DATA_DIR, tenant_id="tenant-a")
    index_documents(chunk_store, fake_embeddings, docs, embedding_model="fake-embed-768")
    return RagService(
        store=chunk_store,
        embeddings=fake_embeddings,
        embedding_model="fake-embed-768",
        reranker=LLMReranker(scripted_llm),
        llm=scripted_llm,
        cache=SemanticCache(),
    )
