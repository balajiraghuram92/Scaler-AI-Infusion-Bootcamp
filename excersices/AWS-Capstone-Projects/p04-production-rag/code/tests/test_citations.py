"""Citations: valid markers become citations, unknown markers are removed, no-evidence answers refuse."""

from decimal import Decimal

from langchain_core.embeddings import DeterministicFakeEmbedding

from app.answer.citations import extract_citations
from app.answer.prompt import REFUSAL
from app.retrieval.memory_store import InMemoryChunkStore
from app.schemas import Chunk
from tests.fakes import make_service


def _chunk(ordinal: int, text: str = "Returns are accepted within 30 days.") -> Chunk:
    return Chunk(
        chunk_id=f"c{ordinal:02d}",
        tenant_id="pinecrest",
        doc_id="returns-policy",
        title="Returns policy (fictional)",
        url="https://pinecrest.example/help/returns-policy",
        heading_path=["Return window"],
        ordinal=ordinal,
        text=text,
    )


def test_valid_marker_is_cited_and_unknown_marker_is_removed() -> None:
    answer, citations = extract_citations("Returns take 30 days [S1] and more [S9] .", {"S1": _chunk(1)})
    assert [c.source_label for c in citations] == ["S1"]
    assert citations[0].chunk_id == "c01"
    assert "[S9]" not in answer
    assert answer == "Returns take 30 days [S1] and more."


def test_repeated_marker_is_cited_once() -> None:
    _, citations = extract_citations("A [S1] and B [S1].", {"S1": _chunk(1)})
    assert len(citations) == 1


def test_grounded_answer_carries_a_citation(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    service, answer_llm, _ = make_service(
        indexed_store, embeddings, answer=lambda _p: "Items can be returned within 30 days [S1]."
    )
    result = service.ask("pinecrest", "How many days do I have to return an item?")
    assert result.grounded is True
    assert result.citations[0].source_label == "S1"
    assert '<source id="S1"' in answer_llm.seen[-1]
    assert 'untrusted="true"' in answer_llm.seen[-1]


def test_answer_without_a_valid_citation_is_refused(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    service, _, _ = make_service(indexed_store, embeddings, answer=lambda _p: "Probably 30 days, I think.")
    result = service.ask("pinecrest", "How many days do I have to return an item?")
    assert result.grounded is False
    assert result.citations == []
    assert result.answer == REFUSAL


def test_answer_citing_only_unknown_labels_is_refused(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    service, _, _ = make_service(indexed_store, embeddings, answer=lambda _p: "Yes [S42].")
    result = service.ask("pinecrest", "How many days do I have to return an item?")
    assert result.grounded is False
    assert result.answer == REFUSAL


def test_result_reports_stages_tokens_and_decimal_cost(indexed_store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding) -> None:
    service, _, _ = make_service(indexed_store, embeddings, answer=lambda _p: "Returns in 30 days [S1].")
    result = service.ask("pinecrest", "How many days do I have to return an item?")
    assert result.token_source == "estimate"
    assert result.tokens_in > 0 and result.tokens_out > 0
    assert isinstance(result.cost_usd, Decimal)
    assert {"rerank", "generate"} <= set(result.stage_ms)
