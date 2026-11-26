"""Shared offline fixtures. Nothing here touches the network or a database."""

from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.ingest.indexer import index_documents
from app.ingest.loader import load_document
from app.retrieval.memory_store import InMemoryChunkStore
from app.schemas import SourceDoc

FIXTURES = Path(__file__).parent / "fixtures"
PINECREST_DIR = FIXTURES / "pinecrest"
TEST_DIM = 32  # small test dimension; production uses RAG_EMBED_DIM (default 768)


@pytest.fixture
def embeddings() -> DeterministicFakeEmbedding:
    return DeterministicFakeEmbedding(size=TEST_DIM)


@pytest.fixture
def store() -> InMemoryChunkStore:
    return InMemoryChunkStore(dim=TEST_DIM)


@pytest.fixture
def pinecrest_docs() -> list[SourceDoc]:
    return [load_document(path, "pinecrest") for path in sorted(PINECREST_DIR.iterdir())]


@pytest.fixture
def indexed_store(store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding, pinecrest_docs: list[SourceDoc]) -> InMemoryChunkStore:
    index_documents(store, embeddings, pinecrest_docs)
    return store
