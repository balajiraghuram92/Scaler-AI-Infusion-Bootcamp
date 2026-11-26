"""LLM reranker: valid JSON reorders candidates; bad output falls back to RRF order and logs a warning."""

import logging

import pytest

from app.retrieval.reranker import LLMReranker, parse_order
from app.schemas import Chunk
from tests.fakes import ScriptedChatModel


def _candidates(count: int) -> list[Chunk]:
    return [
        Chunk(
            chunk_id=f"c{i:02d}",
            tenant_id="pinecrest",
            doc_id=f"doc-{i}",
            title=f"Doc {i}",
            url="https://pinecrest.example/help/doc",
            heading_path=[],
            ordinal=i,
            text=f"candidate text {i}",
        )
        for i in range(count)
    ]


def test_valid_json_reorders_candidates() -> None:
    llm = ScriptedChatModel(responder=lambda _p: '{"order": ["S3", "S1"]}')
    outcome = LLMReranker(llm).rerank("question", _candidates(3), top_n=2)
    assert [c.chunk_id for c in outcome.chunks] == ["c02", "c00"]
    assert outcome.fallback is False


def test_unlisted_candidates_follow_the_listed_ones() -> None:
    llm = ScriptedChatModel(responder=lambda _p: '{"order": ["S2"]}')
    outcome = LLMReranker(llm).rerank("question", _candidates(3), top_n=3)
    assert [c.chunk_id for c in outcome.chunks] == ["c01", "c00", "c02"]


def test_bad_output_falls_back_to_rrf_order_and_logs(caplog: pytest.LogCaptureFixture) -> None:
    llm = ScriptedChatModel(responder=lambda _p: "I prefer the third one.")
    with caplog.at_level(logging.WARNING, logger="rag.events"):
        outcome = LLMReranker(llm).rerank("question", _candidates(3), top_n=2)
    assert outcome.fallback is True
    assert [c.chunk_id for c in outcome.chunks] == ["c00", "c01"]
    assert "reranker_fallback" in caplog.text


def test_parse_order_rejects_labels_outside_the_pool() -> None:
    with pytest.raises(ValueError):
        parse_order('{"order": ["S9"]}', count=3)


def test_parse_order_ignores_duplicate_labels() -> None:
    assert parse_order('{"order": ["S2", "S2", "S1"]}', count=3) == [1, 0]
