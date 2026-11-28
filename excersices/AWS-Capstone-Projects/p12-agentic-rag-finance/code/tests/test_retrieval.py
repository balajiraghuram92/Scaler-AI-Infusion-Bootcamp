"""BM25, the in-memory store, RRF fusion, and the hybrid retriever."""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.ingest.chunking import chunk_corpus
from app.retrieval.bm25 import tokenize
from app.retrieval.build import build_retriever
from app.retrieval.hybrid import rrf_fuse
from app.retrieval.store import InMemoryChunkStore
from tests.fakes import HashingEmbeddings


def _store_with(docs) -> InMemoryChunkStore:
    chunks = chunk_corpus(docs)
    store = InMemoryChunkStore()
    store.add(chunks, [[1.0, 0.0]] * len(chunks))
    return store


def test_bm25_ranks_the_wash_trade_chunk_first(docs):
    # "wash" appears only in the trade surveillance policy, so its chunk wins on keywords.
    store = _store_with(docs)
    top_chunk, _score = store.keyword_search("wash trade", k=1)[0]
    assert top_chunk.doc_id == "trade-surveillance-policy"


def test_rrf_scores_items_that_both_signals_rank_high():
    assert rrf_fuse([["a", "b"], ["b", "a"]])["a"] == pytest.approx(rrf_fuse([["a", "b"], ["b", "a"]])["b"])
    fused = rrf_fuse([["a", "b"], ["a", "c"]])
    assert max(fused, key=fused.get) == "a"


def test_hybrid_returns_at_most_k(retriever):
    assert len(retriever.retrieve("alert closure deadline", k=3)) <= 3


def test_domain_filter_limits_every_result(docs):
    retriever = build_retriever(docs, DeterministicFakeEmbedding(size=32))
    hits = retriever.retrieve("alert escalation", k=4, domains={"escalation"})
    assert hits
    assert all(hit.chunk.domain == "escalation" for hit in hits)


def test_empty_domain_filter_is_rejected(docs):
    store = _store_with(docs)
    with pytest.raises(ValueError, match="empty domain filter"):
        store.keyword_search("wash", k=1, domains=set())


def test_duplicate_chunk_ids_are_rejected(docs):
    chunks = chunk_corpus(docs)
    store = InMemoryChunkStore()
    store.add(chunks, [[1.0]] * len(chunks))
    with pytest.raises(ValueError, match="duplicate"):
        store.add(chunks[:1], [[1.0]])


def test_hybrid_top_hit_for_the_wash_trade_question_is_the_surveillance_policy(docs):
    retriever = build_retriever(docs, HashingEmbeddings(dim=256))
    hits = retriever.retrieve("possible wash trade alert", k=3)
    assert hits[0].chunk.doc_id == "trade-surveillance-policy"


def test_rank_starts_at_zero_so_the_first_place_adds_one_over_k():
    # The site's numbers: k = 60, rank starts at 0, so first place adds 1/60 and 2nd plus 3rd in two lists is 1/61 + 1/62.
    assert rrf_fuse([["a"]])["a"] == pytest.approx(1 / 60)
    fused = rrf_fuse([["x", "b", "c"], ["y", "z", "b"]])  # b is 2nd in one list and 3rd in the other
    assert fused["b"] == pytest.approx(1 / 61 + 1 / 62)
    assert fused["b"] > 1 / 60  # agreement between the two lists beats topping one list


def test_decimal_numbers_stay_one_token():
    # "1.18" must not become "1" and "18": a finance figure is one word for keyword search.
    assert tokenize("Quick ratio was 1.18 and section 2.1") == ["quick", "ratio", "was", "1.18", "and", "section", "2.1"]
