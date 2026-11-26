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
