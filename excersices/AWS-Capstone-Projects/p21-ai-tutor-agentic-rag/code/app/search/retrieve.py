"""Hybrid search over the docs: vector and BM25 candidates, RRF, source filter, token budget.

Order of work for one call: filter to the selected sources, take the top candidates from
each list, fuse with RRF, then keep passages in rank order until the token budget is full.
The embedder must be the same object (same model) that indexed the chunks (pipeline/index.py).
"""

from typing import Protocol

from app.docs_config import BM25_TOP_K, CONTEXT_TOKEN_BUDGET, DENSE_TOP_K, FINAL_TOP_K
from app.pipeline.chunking import count_tokens
from app.search.bm25 import Bm25Index
from app.search.doc_index import DocIndex, IndexRow
from app.search.fusion import apply_budget, rrf


class QueryEmbedder(Protocol):
    def embed_query(self, text: str) -> list[float]: ...


class DocRetriever:
    def __init__(
        self,
        index: DocIndex,
        embedder: QueryEmbedder,
        rows: list[IndexRow] | None = None,
    ) -> None:
        self._index = index
        self._embedder = embedder
        all_rows = rows if rows is not None else index.all_rows()
        self._rows = {row.chunk_id: row for row in all_rows}
        self._bm25 = Bm25Index([(r.chunk_id, r.source, r.search_text) for r in all_rows])

    def search(self, query: str, sources: list[str]) -> list[dict]:
        """Passages for the agent: rank, score, found_by, source, title, heading, url, text."""
        allowed = set(sources)
        dense_rows = self._index.dense(self._embedder.embed_query(query), allowed, DENSE_TOP_K)
        dense_ids = [row.chunk_id for row in dense_rows]
        keyword_ids = self._bm25.ranked(query, allowed, BM25_TOP_K)
        fused = rrf([dense_ids, keyword_ids])
        passages: list[dict] = []
        for chunk_id, score in sorted(fused.items(), key=lambda item: item[1], reverse=True):
            row = self._rows[chunk_id]
            passages.append({
                "rank": len(passages) + 1,
                "score": round(score, 4),
                "found_by": [name for name, ids in (("vector", dense_ids), ("keyword", keyword_ids))
                             if chunk_id in ids],
                "source": row.source,
                "title": row.title,
                "heading": row.heading,
                "url": row.url,
                "text": row.text,
                "tokens": count_tokens(row.text),
            })
        kept = apply_budget(passages, CONTEXT_TOKEN_BUDGET, FINAL_TOP_K)
        for rank, passage in enumerate(kept, start=1):
            passage["rank"] = rank
        return kept
