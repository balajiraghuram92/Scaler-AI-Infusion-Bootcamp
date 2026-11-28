"""Ingest pipeline: normalise, redact PII, chunk, quarantine, embed, replace. Tests run it with fake
embeddings and an in-memory store. Re-ingesting a document replaces all of its chunks (no stale rows).

Instruction lines are counted and logged once per document. Each chunk is then checked on its own: a chunk
that holds an instruction-like line is quarantined (hidden from retrieval, kept for audit)."""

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
from app.security.quarantine import quarantine_chunk

if TYPE_CHECKING:
    from app.retrieval.store import ChunkStore


class IndexReport(BaseModel):
    docs: int
    chunks: int
    injection_lines_stripped: int
    quarantined_chunks: int = 0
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
    quarantined_total = 0
    pii_total: Counter[str] = Counter()
    for doc in docs:
        # The title is written into the answer prompt as an attribute, so it is cleaned like the body.
        clean_title, title_removed = sanitize_text(doc.title)
        body, pii = redact_pii(normalise_text(doc.markdown))
        _, body_removed = sanitize_text(body)  # counted and logged once; the chunks are checked below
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
        raw_chunks = chunk_document(doc.model_copy(update={"title": title, "markdown": body}))
        chunks = [quarantine_chunk(chunk) for chunk in raw_chunks]
        quarantined = sum(1 for chunk in chunks if chunk.quarantined)
        if quarantined:
            log_event("chunk_quarantined", log_level=logging.WARNING, stage="ingest",
                      tenant_id=doc.tenant_id, doc_id=doc.doc_id, chunks=quarantined)
        vectors = embeddings.embed_documents([embed_input(c) for c in chunks]) if chunks else []
        store.replace_document(doc.tenant_id, doc.doc_id, chunks, vectors, embedding_model)
        chunk_total += len(chunks)
        stripped_total += len(removed)
        quarantined_total += quarantined
    return IndexReport(
        docs=len(docs),
        chunks=chunk_total,
        injection_lines_stripped=stripped_total,
        quarantined_chunks=quarantined_total,
        pii_redacted=dict(pii_total),
    )
