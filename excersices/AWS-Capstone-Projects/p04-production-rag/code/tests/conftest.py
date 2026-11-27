"""Shared offline fixtures. Nothing here touches the network or a database.

A fixture imports a later phase's module inside its body (the store), so the phase-1 tests collect
before the store exists.
"""

from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.ingest.indexer import index_documents
from app.ingest.loader import load_document
from app.schemas import SourceDoc
from tests.fakes import TEST_MODEL

FIXTURES = Path(__file__).parent / "fixtures"
PINECREST_DIR = FIXTURES / "pinecrest"
TEST_DIM = 32  # small test dimension; production uses RAG_EMBED_DIM (default 768)


@pytest.fixture
def embeddings() -> DeterministicFakeEmbedding:
    return DeterministicFakeEmbedding(size=TEST_DIM)


@pytest.fixture
def store():  # type: ignore[no-untyped-def]
    from app.retrieval.memory_store import InMemoryChunkStore  # phase 3

    return InMemoryChunkStore(dim=TEST_DIM)


@pytest.fixture
def pinecrest_docs() -> list[SourceDoc]:
    return [load_document(path, "pinecrest") for path in sorted(PINECREST_DIR.iterdir())]


@pytest.fixture
def indexed_store(store, embeddings: DeterministicFakeEmbedding, pinecrest_docs: list[SourceDoc]):  # type: ignore[no-untyped-def]
    index_documents(store, embeddings, pinecrest_docs, TEST_MODEL)
    return store
