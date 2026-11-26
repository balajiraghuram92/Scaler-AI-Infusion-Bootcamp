"""Chunking: deterministic ids, heading paths, overlap continuity, fenced code."""

import pytest

from app.ingest.chunking import chunk_document, make_chunk_id, split_sections, window_text
from app.schemas import SourceDoc


def test_chunking_is_deterministic(pinecrest_docs: list[SourceDoc]) -> None:
    doc = pinecrest_docs[0]
    first = chunk_document(doc)
    second = chunk_document(doc)
    assert [c.chunk_id for c in first] == [c.chunk_id for c in second]
    assert [c.text for c in first] == [c.text for c in second]
    assert len({c.chunk_id for c in first}) == len(first)


def test_chunk_id_depends_on_tenant() -> None:
    assert make_chunk_id("pinecrest", "returns-policy", 0, "x") != make_chunk_id("rival", "returns-policy", 0, "x")
    assert len(make_chunk_id("pinecrest", "returns-policy", 0, "x")) == 16


def test_headings_become_heading_paths(pinecrest_docs: list[SourceDoc]) -> None:
    returns = next(d for d in pinecrest_docs if d.doc_id == "returns-policy")
    chunks = chunk_document(returns)
    window = [c for c in chunks if c.heading_path[-1:] == ["Return window"]]
    assert window
    assert window[0].heading_path == ["Returns policy (fictional)", "Return window"]


def test_overlap_keeps_continuity() -> None:
    text = " ".join(f"w{i}" for i in range(80))
    pieces = window_text(text, max_chars=60, overlap=15)
    assert len(pieces) > 2
    assert all(len(piece) <= 60 for piece in pieces)
    for previous, current in zip(pieces, pieces[1:]):
        assert current.split()[0] in previous.split()


def test_overlap_must_be_smaller_than_window() -> None:
    with pytest.raises(ValueError):
        window_text("abc def", max_chars=10, overlap=10)


def test_fenced_code_is_not_a_heading() -> None:
    sections = split_sections("# Top\n\n```\n# not a heading\n```\n")
    assert len(sections) == 1
    assert sections[0].heading_path == ("Top",)
    assert "# not a heading" in sections[0].text
