"""Loading the fictional policies and chunking them."""

import pytest

from app.ingest.chunking import chunk_corpus, chunk_document
from app.ingest.loader import load_policies
from app.schemas import Document


def test_eight_policies_with_distinct_domains(docs):
    assert len(docs) == 8
    assert len({d.domain for d in docs}) == 8


def test_question_fixture_names_three_expected_docs(case, docs):
    assert len(case.expected_doc_ids) == 3
    assert set(case.expected_doc_ids) <= {d.doc_id for d in docs}


def test_chunk_ids_are_unique_and_every_policy_has_chunk_one(docs):
    ids = [c.chunk_id for c in chunk_corpus(docs)]
    assert len(ids) == len(set(ids))
    for doc in docs:
        assert f"{doc.doc_id}#1" in ids


def test_chunks_respect_the_size_cap(docs):
    assert all(len(c.text) <= 500 for c in chunk_corpus(docs, max_chars=500))


def test_heading_stays_with_the_paragraph_under_it():
    doc = Document(doc_id="x", title="X", domain="d", text="# Title\n\n## Section\n\nBody text here.")
    chunks = chunk_document(doc, max_chars=500)
    assert len(chunks) == 1
    assert chunks[0].text.startswith("# Title")
    assert "Body text here." in chunks[0].text


def test_oversized_paragraph_is_split_under_the_cap():
    doc = Document(doc_id="long", title="Long", domain="d", text="word " * 300)
    chunks = chunk_document(doc, max_chars=100)
    assert len(chunks) > 1
    assert all(len(c.text) <= 100 for c in chunks)


def test_missing_domain_fails_fast(tmp_path):
    (tmp_path / "bad.md").write_text("---\n---\n# Bad\n\nText.", encoding="utf-8")
    with pytest.raises(ValueError, match="domain"):
        load_policies(tmp_path)
