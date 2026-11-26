"""Ingest and the in-memory store: page reader, passage ids, ranking, and the empty-document paths."""

from pathlib import Path

import pytest

from app.ingest.ingest import ingest_document
from app.ingest.readers import MarkdownPageReader, reader_for
from app.retrieval.memory_store import MemoryChunkStore
from tests.helpers import CHESS_Q, FIXTURE, OVERTIME_Q, REFUND_Q, fixture_passages


def _store() -> MemoryChunkStore:
    store = MemoryChunkStore()
    ingest_document(FIXTURE, MarkdownPageReader(), store)
    return store


def test_fixture_has_three_pages_and_eleven_passages_with_page_ids():
    assert len(MarkdownPageReader().read_pages(FIXTURE)) == 3
    ids = [p.passage_id for p in fixture_passages()]
    assert ids == [
        "p1-c1", "p1-c2", "p1-c3", "p1-c4",
        "p2-c1", "p2-c2", "p2-c3",
        "p3-c1", "p3-c2", "p3-c3", "p3-c4",
    ]


def test_ingest_reports_how_many_passages_were_loaded():
    store = MemoryChunkStore()
    assert ingest_document(FIXTURE, MarkdownPageReader(), store) == 11


def test_overtime_question_ranks_its_passage_first():
    top = _store().search(OVERTIME_Q, k=3)

    assert top[0].passage_id == "p2-c1"
    assert top[0].page == 2


def test_refund_question_ranks_the_cancellation_passage_first():
    top = _store().search(REFUND_Q, k=3)

    assert top[0].passage_id == "p2-c2"


def test_off_topic_question_finds_nothing_in_the_handbook():
    assert _store().search(CHESS_Q, k=3) == []


def test_search_rejects_a_non_positive_k():
    with pytest.raises(ValueError):
        _store().search(OVERTIME_Q, k=0)


def test_markdown_without_page_headings_is_rejected(tmp_path: Path):
    doc = tmp_path / "no_pages.md"
    doc.write_text("# A title but no pages\n", encoding="utf-8")

    with pytest.raises(ValueError, match="no '## Page N' headings"):
        MarkdownPageReader().read_pages(doc)


def test_blank_pages_are_rejected_as_having_no_text(tmp_path: Path):
    doc = tmp_path / "blank.md"
    doc.write_text("## Page 1\n\n   \n", encoding="utf-8")

    with pytest.raises(ValueError, match="no text found"):
        ingest_document(doc, MarkdownPageReader(), MemoryChunkStore())


def test_unknown_document_type_is_rejected():
    with pytest.raises(ValueError, match="only .pdf and .md"):
        reader_for(Path("handbook.docx"))
