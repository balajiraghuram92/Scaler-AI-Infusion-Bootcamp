"""Hybrid retrieval: vector hits and keyword hits fused with RRF into one candidate list."""

from collections.abc import Sequence

from app.retrieval.rrf import rrf_fuse
from app.schemas import Chunk, Hit


def fuse_hits(
    vector_hits: Sequence[Hit],
    keyword_hits: Sequence[Hit],
    limit: int,
    rrf_k: int = 60,
) -> list[Chunk]:
    rankings = [
        [hit.chunk.chunk_id for hit in vector_hits],
        [hit.chunk.chunk_id for hit in keyword_hits],
    ]
    by_id = {hit.chunk.chunk_id: hit.chunk for hit in [*vector_hits, *keyword_hits]}
    fused = rrf_fuse(rankings, k=rrf_k)
    return [by_id[chunk_id] for chunk_id, _ in fused[:limit]]
