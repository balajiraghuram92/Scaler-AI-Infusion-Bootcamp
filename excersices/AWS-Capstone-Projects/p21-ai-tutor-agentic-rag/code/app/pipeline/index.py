"""Step 4: embed each chunk's search_text and write it to the vector index. Re-runnable.

Batches of 100 texts per embedding call. Upsert by chunk_id, then delete rows whose chunk no
longer exists, so a rerun after a page is removed leaves no stale rows.
The embedder must be the same model used for queries (retrieve.py). Mixing models is the bug
the site warns about: the vectors live in different spaces.
"""

from typing import Protocol

from app.search.doc_index import DocIndex, IndexRow

BATCH_SIZE = 100


class DocEmbedder(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...


def index_chunks(
    chunks: list[dict],
    embedder: DocEmbedder,
    index: DocIndex,
    batch_size: int = BATCH_SIZE,
) -> int:
    """Embed and upsert every chunk. Returns the number of chunks indexed."""
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]
        vectors = embedder.embed_documents([chunk["search_text"] for chunk in batch])
        index.upsert([
            IndexRow(
                chunk_id=chunk["chunk_id"],
                source=chunk["source"],
                title=chunk["title"],
                url=chunk["url"],
                heading=chunk["heading"],
                text=chunk["text"],
                search_text=chunk["search_text"],
                embedding=vector,
            )
            for chunk, vector in zip(batch, vectors, strict=True)
        ])
    index.delete_missing({chunk["chunk_id"] for chunk in chunks})
    return len(chunks)
