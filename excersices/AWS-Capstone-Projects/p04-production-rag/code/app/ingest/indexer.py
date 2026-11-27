"""Ingest pipeline: normalise, redact PII, sanitize, chunk, embed, replace. Tests run it with fake
embeddings and an in-memory store. Re-ingesting a document replaces all of its chunks (no stale rows)."""

import logging
from collections import Counter
from collections.abc import Sequence
from typing import TYPE_CHECKING

from langchain_core.embeddings import Embeddings
from pydantic import BaseModel, Field

from app.ingest.chunking import chunk_document
from app.ingest.cleaning import normalise_text
from app.obs import log_event
from app.schemas import Chunk, SourceDoc
from app.security.injection import sanitize_text
from app.security.pii import redact_pii

if TYPE_CHECKING:
    from app.retrieval.store import ChunkStore


class IndexReport(BaseModel):
    docs: int
    chunks: int
    injection_lines_stripped: int
    pii_redacted: dict[str, int] = Field(default_factory=dict)


def embed_input(chunk: Chunk) -> str:
    """Text that gets embedded: title and heading path give the vector context the body lacks."""
    return f"{' > '.join([chunk.title, *chunk.heading_path])}\n{chunk.text}"


def index_documents(
    store: "ChunkStore",
    embeddings: Embeddings,
    docs: Sequence[SourceDoc],
    embedding_model: str,
) -> IndexReport:
    if not embedding_model.strip():
        raise ValueError("embedding_model must name the model that makes the vectors")
    chunk_total = 0
    stripped_total = 0
    pii_total: Counter[str] = Counter()
    for doc in docs:
        # The title is written into the answer prompt as an attribute, so it is cleaned like the body.
        clean_title, title_removed = sanitize_text(doc.title)
        body, pii = redact_pii(normalise_text(doc.markdown))
        clean_markdown, body_removed = sanitize_text(body)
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
        if pii:
            # Counts only: the redacted values are never logged.
            log_event("pii_redacted", stage="ingest", tenant_id=doc.tenant_id, doc_id=doc.doc_id, counts=dict(pii))
        pii_total.update(pii)
        title = " ".join(clean_title.split()) or doc.doc_id
        chunks = chunk_document(doc.model_copy(update={"title": title, "markdown": clean_markdown}))
        vectors = embeddings.embed_documents([embed_input(c) for c in chunks]) if chunks else []
        store.replace_document(doc.tenant_id, doc.doc_id, chunks, vectors, embedding_model)
        chunk_total += len(chunks)
        stripped_total += len(removed)
    return IndexReport(
        docs=len(docs),
        chunks=chunk_total,
        injection_lines_stripped=stripped_total,
        pii_redacted=dict(pii_total),
    )
