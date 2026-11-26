"""Chunk, embed and write through a TutorStore.

Lessons have owner_id None. Notes have the uploading user's id. The stored chunk_id is
prefixed with the owner ('@lessons' for shared lessons), so two users' notes with the same
file name and section cannot overwrite each other. '@' is not allowed in user ids.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from app.ingest.chunk import chunk_markdown
from app.retrieval.store import StoredChunk, TutorStore

SHARED_PREFIX = "@lessons"


class DocEmbedder(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...


def ingest_text(
    source: str,
    text: str,
    *,
    store: TutorStore,
    embedder: DocEmbedder,
    owner_id: str | None,
) -> int:
    """Chunk one markdown document, embed it, and store it. Returns the chunk count."""
    chunks = chunk_markdown(source, text)
    if not chunks:
        return 0
    vectors = embedder.embed_documents([chunk.text for chunk in chunks])
    prefix = owner_id or SHARED_PREFIX
    store.add(
        [
            StoredChunk(
                chunk_id=f"{prefix}/{chunk.chunk_id}",
                source=chunk.source,
                section=chunk.section,
                text=chunk.text,
                owner_id=owner_id,
                embedding=vector,
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
    )
    return len(chunks)


def ingest_dir(root: Path, *, store: TutorStore, embedder: DocEmbedder) -> int:
    """Ingest every *.md file in a folder as shared lessons."""
    total = 0
    for path in sorted(root.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        total += ingest_text(path.name, text, store=store, embedder=embedder, owner_id=None)
    return total
