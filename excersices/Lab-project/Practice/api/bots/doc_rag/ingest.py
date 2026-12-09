"""Document ingestion pipeline: load, clean, redact PII, chunk, quarantine, embed, replace."""

import logging
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from langchain_core.embeddings import Embeddings
from pydantic import BaseModel, Field

from bots.doc_rag.chunking import chunk_document
from bots.doc_rag.cleaning import html_to_markdown, normalise_text
from bots.doc_rag.retrieval import ChunkStore
from bots.doc_rag.schemas import Chunk, SourceDoc
from bots.doc_rag.security import quarantine_chunk, redact_pii, sanitize_text

logger = logging.getLogger("doc_rag.ingest")

PUBLIC_BASE_URL = "https://pinecrest.example/help"
DATA_DIR = Path(__file__).resolve().parent / "data" / "pinecrest"


class IndexReport(BaseModel):
    docs: int
    chunks: int
    injection_lines_stripped: int
    quarantined_chunks: int = 0
    pii_redacted: dict[str, int] = Field(default_factory=dict)


def doc_url(doc_id: str) -> str:
    return f"{PUBLIC_BASE_URL}/{doc_id}"


def _title_of(markdown: str, fallback: str) -> str:
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def load_document(path: Path, tenant_id: str, access: list[str] | None = None) -> SourceDoc:
    suffix = path.suffix.lower()
    if suffix in {".md", ".markdown"}:
        markdown = path.read_text(encoding="utf-8")
    elif suffix in {".html", ".htm"}:
        markdown = html_to_markdown(path.read_text(encoding="utf-8"))
    else:
        raise ValueError(f"unsupported source type: {path.name}")
    if not markdown.strip():
        raise ValueError(f"{path.name} has no text to index")
    doc_id = path.stem
    return SourceDoc(
        tenant_id=tenant_id,
        doc_id=doc_id,
        title=_title_of(markdown, fallback=doc_id),
        url=doc_url(doc_id),
        markdown=markdown,
        access=access or ["public"],
    )


def load_directory(directory: Path, tenant_id: str) -> list[SourceDoc]:
    docs: list[SourceDoc] = []
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.suffix.lower() in {".md", ".markdown", ".html", ".htm"}:
            docs.append(load_document(path, tenant_id))
    return docs


def embed_input(chunk: Chunk) -> str:
    return f"{' > '.join([chunk.title, *chunk.heading_path])}\n{chunk.text}"


def index_documents(
    store: ChunkStore,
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
        clean_title, title_removed = sanitize_text(doc.title)
        body, pii = redact_pii(normalise_text(doc.markdown))
        _, body_removed = sanitize_text(body)
        removed = [*title_removed, *body_removed]
        for line in removed:
            logger.warning("injection_line_stripped stage=ingest tenant=%s doc=%s line=%r", doc.tenant_id, doc.doc_id, line)
        pii_total.update(pii)
        title = " ".join(clean_title.split()) or doc.doc_id
        raw_chunks = chunk_document(doc.model_copy(update={"title": title, "markdown": body}))
        chunks = [quarantine_chunk(chunk) for chunk in raw_chunks]
        quarantined = sum(1 for chunk in chunks if chunk.quarantined)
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
