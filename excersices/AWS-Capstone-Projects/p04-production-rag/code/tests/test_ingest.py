"""Parsing and loading: HTML to Markdown, titles from the first H1, and the indexer report."""

from pathlib import Path

from app.ingest.html_markdown import html_to_markdown
from app.ingest.indexer import index_documents
from app.ingest.loader import load_document
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.retrieval.memory_store import InMemoryChunkStore
from app.schemas import SourceDoc

FIXTURES = Path(__file__).parent / "fixtures" / "pinecrest"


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
    store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding, pinecrest_docs: list[SourceDoc]
) -> None:
    report = index_documents(store, embeddings, pinecrest_docs)
    assert report.docs == 8
    assert report.chunks >= 8
    assert report.injection_lines_stripped == 1
    assert len(store.list_chunks("pinecrest")) == report.chunks
