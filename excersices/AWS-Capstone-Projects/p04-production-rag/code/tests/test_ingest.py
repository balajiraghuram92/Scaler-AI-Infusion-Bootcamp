"""Parsing and loading: HTML to Markdown, titles from the first H1, the indexer report, and re-ingest."""

from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.access import PUBLIC
from app.ingest.html_markdown import html_to_markdown
from app.ingest.indexer import index_documents
from app.ingest.loader import load_document
from app.schemas import SourceDoc
from tests.fakes import TEST_MODEL

FIXTURES = Path(__file__).parent / "fixtures" / "pinecrest"
PUBLIC_ONLY = frozenset({PUBLIC})


def test_html_becomes_headings_and_text_without_script() -> None:
    markdown = html_to_markdown((FIXTURES / "shipping.html").read_text(encoding="utf-8"))
    assert markdown.startswith("# Shipping")
    assert "## Express delivery" in markdown
    assert "Express delivery arrives in 2 business days" in markdown
    assert "not content" not in markdown
    assert "<" not in markdown


def test_markdown_title_comes_from_the_first_h1() -> None:
    doc = load_document(FIXTURES / "returns-policy.md", "pinecrest")
    assert doc.title == "Returns policy (fictional)"
    assert doc.doc_id == "returns-policy"
    assert doc.url == "https://pinecrest.example/help/returns-policy"


def test_html_document_loads_with_its_title() -> None:
    doc = load_document(FIXTURES / "shipping.html", "pinecrest")
    assert doc.title == "Shipping"


def test_fixture_has_eight_pages(pinecrest_docs: list[SourceDoc]) -> None:
    assert len(pinecrest_docs) == 8


def test_indexer_reports_counts(
    store, embeddings: DeterministicFakeEmbedding, pinecrest_docs: list[SourceDoc]
) -> None:
    report = index_documents(store, embeddings, pinecrest_docs, TEST_MODEL)
    assert report.docs == 8
    assert report.chunks >= 8
    assert report.injection_lines_stripped == 1
    assert report.quarantined_chunks == 1
    # Quarantined chunks are stored but not listed, so the visible count plus the quarantined count is the total.
    assert len(store.list_chunks("pinecrest", PUBLIC_ONLY)) + report.quarantined_chunks == report.chunks


def test_indexer_refuses_an_empty_model_name(
    store, embeddings: DeterministicFakeEmbedding, pinecrest_docs: list[SourceDoc]
) -> None:
    with pytest.raises(ValueError):
        index_documents(store, embeddings, pinecrest_docs, "  ")


def test_reingest_replaces_stale_chunks(store, embeddings: DeterministicFakeEmbedding) -> None:
    # Version 1 has three sections; version 2 of the same document has only one.
    long_doc = SourceDoc(
        tenant_id="pinecrest", doc_id="returns", title="Returns", url="https://pinecrest.example/help/returns",
        markdown="# Returns\n## A\nFirst rule.\n## B\nSecond rule.\n## C\nThird rule.",
    )
    short_doc = long_doc.model_copy(update={"markdown": "# Returns\n## A\nOnly rule now."})
    index_documents(store, embeddings, [long_doc], TEST_MODEL)
    assert len(store.list_chunks("pinecrest", PUBLIC_ONLY)) == 3
    index_documents(store, embeddings, [short_doc], TEST_MODEL)
    remaining = store.list_chunks("pinecrest", PUBLIC_ONLY)
    assert [chunk.text for chunk in remaining] == ["Only rule now."]
