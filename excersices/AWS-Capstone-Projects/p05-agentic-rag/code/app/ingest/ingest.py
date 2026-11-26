"""Read one document, chunk it and load it into a store. Runs once at startup."""

from pathlib import Path

from app.ingest.chunker import chunk_pages
from app.ingest.readers import PageReader
from app.retrieval.store import ChunkStore


def ingest_document(path: Path, reader: PageReader, store: ChunkStore) -> int:
    passages = chunk_pages(reader.read_pages(path), source=path.name)
    if not passages:
        raise ValueError(f"no text found in {path.name}")
    return store.add(passages)
