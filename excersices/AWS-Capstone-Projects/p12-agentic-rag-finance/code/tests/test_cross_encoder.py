"""Reranker interface with a fake cross-encoder: the best top_n by score, ties keep order, bad scorers are refused,
and pattern 10 with a cross-encoder makes no rerank call (one answer call only)."""

import pytest

from app.config import RERANK_TOP_N
from app.patterns.rerank_answer import answer as hybrid_rerank_answer
from app.retrieval.reranker import CrossEncoderReranker
from app.schemas import Chunk
from tests.fakes import DEFAULT_RESPONSES, ScriptedChatModel


def overlap_scorer(pairs):
    """Fake cross-encoder: one score per (question, chunk) pair, the number of shared words."""
    return [float(len(set(q.lower().split()) & set(t.lower().split()))) for q, t in pairs]


def _chunks(*texts):
    return [Chunk(chunk_id=f"doc#{i}", doc_id="doc", title="Doc", domain="d", text=t)
            for i, t in enumerate(texts, start=1)]


def test_keeps_the_best_top_n_and_ties_keep_the_original_order():
    chunks = _chunks("quick ratio policy", "lunch menu", "quick ratio was 1.18", "quick ratio")
    kept = CrossEncoderReranker(overlap_scorer).rank("quick ratio", chunks, top_n=2)
    assert [c.chunk_id for c in kept] == ["doc#1", "doc#3"]


def test_an_empty_pool_gives_an_empty_result():
    assert CrossEncoderReranker(overlap_scorer).rank("q", [], top_n=2) == []


def test_a_scorer_that_returns_the_wrong_number_of_scores_is_refused():
    with pytest.raises(ValueError, match="scores"):
        CrossEncoderReranker(lambda pairs: [1.0]).rank("q", _chunks("a", "b"), top_n=1)


def test_top_n_must_be_positive():
    with pytest.raises(ValueError):
        CrossEncoderReranker(overlap_scorer).rank("q", _chunks("a"), top_n=0)


def test_pattern_10_with_a_cross_encoder_makes_no_rerank_call(retriever, case):
    model = ScriptedChatModel(responses=dict(DEFAULT_RESPONSES))
    result = hybrid_rerank_answer(case.question, retriever, model, reranker=CrossEncoderReranker(overlap_scorer))
    assert model.calls.count("rerank") == 0
    assert result.llm_calls == 1  # the answer call only
    assert len(result.contexts) == RERANK_TOP_N
