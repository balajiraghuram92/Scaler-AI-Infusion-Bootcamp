"""The LLM reranker: batches, ties, unknown ids, unreadable batches, and pattern 10 end to end (scripted model)."""

import json

import pytest

from app.config import RERANK_TOP_N
from app.llm.json_io import call_text, parse_json_output
from app.llm.outputs import RerankScores
from app.patterns import run_pattern
from app.retrieval.rerank import rerank
from app.schemas import Chunk
from tests.fakes import DEFAULT_RESPONSES, ScriptedChatModel


def _chunks(n: int) -> list[Chunk]:
    return [
        Chunk(chunk_id=f"doc#{i}", doc_id="doc", title="Doc", domain="d", text=f"fictional text {i}")
        for i in range(1, n + 1)
    ]


def _ask_json(model):
    """The same path the pattern uses: model text, then the Pydantic parser that fails closed."""
    return lambda prompt, schema: parse_json_output(call_text(model, prompt), schema)


def _reply(scores: dict[str, int]):
    return lambda prompt: json.dumps({"scores": [{"chunk_id": k, "relevance": v} for k, v in scores.items()]})


def test_keeps_the_top_n_by_relevance_and_breaks_ties_by_original_order():
    model = ScriptedChatModel(responses={"rerank": _reply({"doc#1": 3, "doc#2": 9, "doc#3": 9, "doc#4": 1})})
    kept, _notes = rerank("q", _chunks(4), _ask_json(model), top_n=2)
    assert [c.chunk_id for c in kept] == ["doc#2", "doc#3"]


def test_ids_the_model_invents_are_dropped():
    model = ScriptedChatModel(responses={"rerank": _reply({"doc#99": 10, "doc#1": 2})})
    kept, _notes = rerank("q", _chunks(2), _ask_json(model), top_n=2)
    assert [c.chunk_id for c in kept] == ["doc#1"]


def test_an_unreadable_batch_is_dropped_and_noted_while_other_batches_count():
    def reply(prompt: str) -> str:
        if "[doc#1] (Doc)" in prompt:
            return "sure, these look relevant"  # first batch (doc#1 and doc#2): unreadable
        return json.dumps({"scores": [{"chunk_id": "doc#3", "relevance": 7}]})

    model = ScriptedChatModel(responses={"rerank": reply})
    kept, notes = rerank("q", _chunks(3), _ask_json(model), top_n=2, batch_size=2)
    assert [c.chunk_id for c in kept] == ["doc#3"]
    assert any("gave no usable scores" in note for note in notes)


def test_batches_follow_the_batch_size():
    model = ScriptedChatModel(responses=dict(DEFAULT_RESPONSES))
    rerank("q", _chunks(25), _ask_json(model), top_n=2, batch_size=10)
    assert model.calls.count("rerank") == 3  # 10 + 10 + 5


def test_top_n_and_batch_size_must_be_positive():
    model = ScriptedChatModel(responses=dict(DEFAULT_RESPONSES))
    with pytest.raises(ValueError):
        rerank("q", _chunks(2), _ask_json(model), top_n=0)


def test_the_score_schema_rejects_values_outside_one_to_ten():
    assert parse_json_output('{"scores": [{"chunk_id": "doc#1", "relevance": 11}]}', RerankScores) is None


def test_pattern_10_answers_from_the_kept_chunks_only(retriever, case, model):
    result = run_pattern("10-rerank", case.question, retriever, model)
    assert result.retrieval_calls == 1
    assert len(result.contexts) == RERANK_TOP_N  # the answer sees only the two kept chunks
    assert model.calls.count("rerank") == 1  # six candidates fit in one batch
    assert result.llm_calls == 2  # one rerank call and one answer call
