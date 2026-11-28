"""Reciprocal Rank Fusion and the per-call token budget (pure Python).

RRF uses only positions, so vector cosines and BM25 scores never have to share a scale.
Reused from the lesson extension (retrieval/hybrid.py): the same formula, k = 60.
"""

from app.docs_config import RRF_K


def rrf(ranked_lists: list[list[str]], k: int = RRF_K) -> dict[str, float]:
    """Score per id: the sum over lists of 1 / (k + rank), rank starting at 1."""
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, chunk_id in enumerate(ranked, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return scores


def apply_budget(passages: list[dict], token_budget: int, max_passages: int) -> list[dict]:
    """Keep passages in rank order while they fit the token budget.

    A passage that does not fit is skipped, and the next smaller one may still fit.
    Each passage must carry a 'tokens' count.
    """
    kept: list[dict] = []
    used = 0
    for passage in passages:
        if len(kept) == max_passages:
            break
        if used + passage["tokens"] > token_budget:
            continue
        used += passage["tokens"]
        kept.append(passage)
    return kept
