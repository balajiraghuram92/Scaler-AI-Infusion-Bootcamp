"""Locally scoped fixtures for offline agentic_rag tests reusing doc_rag's RagService."""

import pytest

from bots.doc_rag.ingest import DATA_DIR, index_documents, load_directory
from bots.doc_rag.reranker import LLMReranker
from bots.doc_rag.retrieval import InMemoryChunkStore
from bots.doc_rag.service import RagService
from tests.doc_rag.fakes import DeterministicFakeEmbeddings, ScriptedRagLLM


@pytest.fixture
def rag_service_for_agentic() -> RagService:
    store = InMemoryChunkStore(dim=768)
    embed = DeterministicFakeEmbeddings(dim=768)
    docs = load_directory(DATA_DIR, tenant_id="user-1")
    index_documents(store, embed, docs, "fake-embed-768")
    dummy_llm = ScriptedRagLLM()
    return RagService(
        store=store,
        embeddings=embed,
        embedding_model="fake-embed-768",
        reranker=LLMReranker(dummy_llm),
        llm=dummy_llm,
    )
