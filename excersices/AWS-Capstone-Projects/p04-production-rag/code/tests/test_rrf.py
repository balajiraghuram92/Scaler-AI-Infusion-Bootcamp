"""Reciprocal Rank Fusion arithmetic on small hand-checked rankings."""

import pytest

from app.retrieval.rrf import rrf_fuse


def test_fusion_scores_match_formula() -> None:
    # 'a' is rank 1 in the first list and rank 2 in the second.
    fused = dict(rrf_fuse([["a", "b"], ["c", "a"]], k=60))
    assert fused["a"] == pytest.approx(1 / 61 + 1 / 62)
    assert fused["c"] == pytest.approx(1 / 61)
    assert fused["b"] == pytest.approx(1 / 62)


def test_fusion_orders_by_score() -> None:
    order = [item for item, _ in rrf_fuse([["a", "b"], ["c", "a"]], k=60)]
    assert order == ["a", "c", "b"]


def test_item_counts_once_per_ranking() -> None:
    fused = dict(rrf_fuse([["a", "a", "b"]], k=60))
    assert fused["a"] == pytest.approx(1 / 61)
    assert fused["b"] == pytest.approx(1 / 63)


def test_k_must_be_positive() -> None:
    with pytest.raises(ValueError):
        rrf_fuse([["a"]], k=0)
