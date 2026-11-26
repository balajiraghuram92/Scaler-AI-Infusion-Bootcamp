"""Build an in-memory hybrid retriever from policy documents: chunk, embed, store."""

from langchain_core.embeddings import Embeddings

from app.config import CHUNK_MAX_CHARS
from app.ingest.chunking import chunk_corpus
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.store import InMemoryChunkStore
from app.schemas import Document


def build_retriever(
    docs: list[Document], embeddings: Embeddings, max_chars: int = CHUNK_MAX_CHARS
) -> HybridRetriever:
    chunks = chunk_corpus(docs, max_chars)
    if not chunks:
        raise ValueError("no chunks to index")
    vectors = embeddings.embed_documents([chunk.text for chunk in chunks])
    store = InMemoryChunkStore()
    store.add(chunks, vectors)
    return HybridRetriever(store, embeddings)
