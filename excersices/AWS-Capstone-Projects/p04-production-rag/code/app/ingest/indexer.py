"""Ingest pipeline: sanitize, chunk, embed, store. Tests run it with fake embeddings and an in-memory store."""

import logging
from collections.abc import Sequence

from langchain_core.embeddings import Embeddings
from pydantic import BaseModel

from app.ingest.chunking import chunk_document
from app.obs import log_event
from app.retrieval.store import ChunkStore
from app.schemas import Chunk, SourceDoc
from app.security.injection import sanitize_text


class IndexReport(BaseModel):
    docs: int
    chunks: int
    injection_lines_stripped: int


def embed_input(chunk: Chunk) -> str:
    """Text that gets embedded: title and heading path give the vector context the body lacks."""
    return f"{' > '.join([chunk.title, *chunk.heading_path])}\n{chunk.text}"


def index_documents(
    store: ChunkStore,
    embeddings: Embeddings,
    docs: Sequence[SourceDoc],
) -> IndexReport:
    chunk_total = 0
    stripped_total = 0
    for doc in docs:
        # The title is written into the answer prompt as an attribute, so it is cleaned like the body.
        clean_title, title_removed = sanitize_text(doc.title)
        clean_markdown, body_removed = sanitize_text(doc.markdown)
        removed = [*title_removed, *body_removed]
        for line in removed:
            log_event(
                "injection_line_stripped",
                log_level=logging.WARNING,
                stage="ingest",
                tenant_id=doc.tenant_id,
                doc_id=doc.doc_id,
                line=line,
            )
        title = " ".join(clean_title.split()) or doc.doc_id
        chunks = chunk_document(doc.model_copy(update={"title": title, "markdown": clean_markdown}))
        if chunks:
            vectors = embeddings.embed_documents([embed_input(c) for c in chunks])
            store.upsert(doc.tenant_id, chunks, vectors)
        chunk_total += len(chunks)
        stripped_total += len(removed)
    return IndexReport(docs=len(docs), chunks=chunk_total, injection_lines_stripped=stripped_total)
