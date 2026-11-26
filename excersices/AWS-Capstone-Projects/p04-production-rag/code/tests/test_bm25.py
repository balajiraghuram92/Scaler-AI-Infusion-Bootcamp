"""BM25 on the Pinecrest fixture. Each query has one clearly right document."""

import pytest

from app.ingest.chunking import chunk_document
from app.retrieval.bm25 import Bm25Index, tokenize
from app.schemas import SourceDoc


@pytest.fixture
def index(pinecrest_docs: list[SourceDoc]) -> Bm25Index:
    chunks = [chunk for doc in pinecrest_docs for chunk in chunk_document(doc)]
    return Bm25Index(chunks)


def test_tokenize_drops_stop_words_but_keeps_negation() -> None:
    assert tokenize("Is the item NOT returnable?") == ["item", "not", "returnable"]


@pytest.mark.parametrize(
    ("query", "expected_doc"),
    [
        ("is an unworn item returnable", "returns-policy"),
        ("waterproof reproofing spray", "care-instructions"),
        ("chest measurement for a jacket", "size-guide"),
        ("loyalty points credit", "loyalty-program"),
        ("express delivery fee", "shipping"),
        ("dog patio", "community-faq"),
        ("warranty on zips", "warranty"),
        ("monday saturday 8 pm", "store-hours"),
    ],
)
def test_top_hit_is_the_right_document(index: Bm25Index, query: str, expected_doc: str) -> None:
    hits = index.search(query, k=3)
    assert hits, "expected at least one keyword hit"
    assert hits[0].chunk.doc_id == expected_doc


def test_scores_are_sorted_and_positive(index: Bm25Index) -> None:
    hits = index.search("warranty zips claim", k=5)
    scores = [hit.score for hit in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(score > 0 for score in scores)


def test_no_match_returns_empty(index: Bm25Index) -> None:
    assert index.search("zeppelin", k=3) == []
