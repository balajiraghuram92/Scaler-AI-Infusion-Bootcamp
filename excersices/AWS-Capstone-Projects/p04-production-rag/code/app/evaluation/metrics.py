"""Ranking metrics with binary relevance, on ranked document ids.

A document counts once, at its first position, so several chunks of one page cannot push a score
above its bound. Metrics are plain floats. Money and cost use Decimal elsewhere (app/cost.py).
"""

import math
from collections.abc import Collection, Sequence


def _distinct(ranked: Sequence[str]) -> list[str]:
    """Keep the first position of each id, in order."""
    return list(dict.fromkeys(ranked))


def recall_at_k(ranked: Sequence[str], relevant: Collection[str], k: int) -> float:
    if not relevant:
        return 0.0
    hits = len(set(_distinct(ranked)[:k]) & set(relevant))
    return hits / len(set(relevant))


def reciprocal_rank(ranked: Sequence[str], relevant: Collection[str]) -> float:
    for position, item in enumerate(_distinct(ranked), start=1):
        if item in relevant:
            return 1.0 / position
    return 0.0


def ndcg_at_k(ranked: Sequence[str], relevant: Collection[str], k: int) -> float:
    gains = sum(
        1.0 / math.log2(position + 1)
        for position, item in enumerate(_distinct(ranked)[:k], start=1)
        if item in relevant
    )
    ideal_hits = min(len(set(relevant)), k)
    ideal = sum(1.0 / math.log2(position + 1) for position in range(1, ideal_hits + 1))
    return gains / ideal if ideal else 0.0


def precision_at_k(ranked: Sequence[str], relevant: Collection[str], k: int) -> float:
    """Relevant items in the top k, divided by k (the course definition, Module 10)."""
    if k <= 0:
        raise ValueError("k must be positive")
    top = _distinct(ranked)[:k]
    return sum(1 for item in top if item in relevant) / k


def context_precision(ranked: Sequence[str], relevant: Collection[str]) -> float:
    """Mean of precision@i over the ranks i that hold a relevant item (RAGAS context precision)."""
    precisions: list[float] = []
    hits = 0
    for position, item in enumerate(_distinct(ranked), start=1):
        if item in relevant:
            hits += 1
            precisions.append(hits / position)
    return sum(precisions) / len(precisions) if precisions else 0.0


def refusal_accuracy(outcomes: Sequence[tuple[bool, bool]]) -> float:
    """Each outcome is (answerable, refused). Correct means refused exactly when not answerable."""
    if not outcomes:
        raise ValueError("no refusal outcomes were given")
    correct = sum(1 for answerable, refused in outcomes if refused == (not answerable))
    return correct / len(outcomes)
