"""Phase S5 retrieval tests: RRF, source filter before ranking, token budget, BM25 rescue, hit@6.

Offline. The fixture pages are FICTIONAL, so the hit@6 check here is weak by design; the live
check on the real corpus is phase S9. Fake embeddings are noise unless a test sets them.
"""

import json
from pathlib import Path

from langchain_core.embeddings import DeterministicFakeEmbedding

from app.docs_config import SOURCES
from app.pipeline.corpus import chunk_documents, read_documents
from app.pipeline.index import index_chunks
from app.search.bm25 import Bm25Index
from app.search.doc_index import IndexRow, MemoryDocIndex
from app.search.fusion import apply_budget, rrf
from app.search.retrieve import DocRetriever

FIXTURES = Path(__file__).parent / "fixtures" / "docs"


class FixedEmbedder:
    """Returns a fixed query vector, so the dense ranking is known in advance."""

    def __init__(self, vector):
        self._vector = vector

    def embed_query(self, text):
        return self._vector


def _fixture_retriever():
    documents = read_documents(FIXTURES, SOURCES)
    chunks = chunk_documents(documents)
    embedder = DeterministicFakeEmbedding(size=16)
    index = MemoryDocIndex()
    index_chunks(chunks, embedder, index)
    return DocRetriever(index, embedder)


def test_rrf_scores_follow_the_formula_and_order():
    scores = rrf([["a", "b"], ["b", "c"]], k=60)
    assert scores["b"] > scores["a"] > scores["c"]
    assert abs(scores["b"] - (1 / 62 + 1 / 61)) < 1e-12
    assert abs(scores["a"] - 1 / 61) < 1e-12


def test_source_filter_applies_before_ranking():
    retriever = _fixture_retriever()
    passages = retriever.search("handoff guardrail tripwire", ["peft"])
    assert passages == [] or all(p["source"] == "peft" for p in passages)
    trl_only = retriever.search("handoff", ["trl"])
    assert all(p["source"] == "trl" for p in trl_only)


def test_token_budget_skips_a_passage_that_does_not_fit():
    passages = [{"tokens": 3000}, {"tokens": 1500}, {"tokens": 800}]
    kept = apply_budget(passages, token_budget=4000, max_passages=6)
    assert [p["tokens"] for p in kept] == [3000, 800]


def test_passage_count_is_capped():
    passages = [{"tokens": 10} for _ in range(10)]
    assert len(apply_budget(passages, token_budget=4000, max_passages=6)) == 6


def test_bm25_rescues_a_chunk_that_vector_search_misses():
    # Twenty chunks point along the query vector; the target points away from it.
    query_vector = [1.0, 0.0]
    rows = [
        IndexRow(chunk_id=f"peft/filler#{i}", source="peft", title="Filler", url="https://x/filler",
                 heading="", text="general notes about training", search_text="general notes",
                 embedding=[1.0, 0.01 * i])
        for i in range(20)
    ]
    target = IndexRow(chunk_id="peft/target#0", source="peft", title="Target", url="https://x/target",
                      heading="", text="call merge_and_unload to fold the adapter",
                      search_text="merge_and_unload fold adapter", embedding=[0.0, 1.0])
    rows.append(target)
    index = MemoryDocIndex()
    index.upsert(rows)
    retriever = DocRetriever(index, FixedEmbedder(query_vector), rows=rows)

    dense_only = [row.chunk_id for row in index.dense(query_vector, {"peft"}, 15)]
    assert target.chunk_id not in dense_only
    hits = retriever.search("merge_and_unload", ["peft"])
    assert any(p["url"] == "https://x/target" for p in hits)
    found = next(p for p in hits if p["url"] == "https://x/target")
    assert found["found_by"] == ["keyword"]


def test_bm25_tokens_keep_snake_case_names_whole():
    index = Bm25Index([("a", "peft", "call merge_and_unload now"), ("b", "peft", "merge and unload")])
    assert index.ranked("merge_and_unload", {"peft"}, 5) == ["a"]


def test_top_six_on_the_fixture_queries():
    retriever = _fixture_retriever()
    queries = json.loads((FIXTURES / "eval_docs.json").read_text(encoding="utf-8"))["queries"]
    assert len(queries) == 10
    hits = 0
    for item in queries:
        urls = [p["url"] for p in retriever.search(item["question"], list(SOURCES))]
        hits += item["expected_url"] in urls[:6]
    assert hits == 10, f"hit@6 on the fictional fixture: {hits}/10"
