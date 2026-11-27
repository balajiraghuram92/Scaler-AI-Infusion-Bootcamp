"""Long paragraphs are cut into overlapping pieces at word boundaries; short ones stay whole."""

import pytest

from app.ingest.chunker import chunk_pages, split_long


def _words(count: int) -> str:
    return " ".join(f"w{n:04d}" for n in range(count))


def test_a_short_paragraph_is_kept_whole():
    assert split_long("A short paragraph.", max_chars=100, overlap=10) == ["A short paragraph."]


def test_a_long_paragraph_is_cut_into_pieces_no_longer_than_the_limit():
    pieces = split_long(_words(600), max_chars=300, overlap=40)

    assert len(pieces) > 2
    assert all(len(piece) <= 300 for piece in pieces)


def test_neighbouring_pieces_overlap_so_no_word_is_lost():
    pieces = split_long(_words(600), max_chars=300, overlap=40)

    for before, after in zip(pieces, pieces[1:]):
        first_word_of_next = after.split()[0]
        assert first_word_of_next in before  # the next piece starts inside the previous one


def test_every_word_of_the_paragraph_appears_in_some_piece():
    text = _words(600)
    pieces = split_long(text, max_chars=300, overlap=40)

    assert set(text.split()) <= set(" ".join(pieces).split())


def test_a_long_paragraph_becomes_several_numbered_passages():
    pages = [_words(600), "A short second paragraph."]

    passages = chunk_pages(pages, source="long.md")

    ids = [p.passage_id for p in passages]
    assert ids[0] == "p1-c1" and ids[1] == "p1-c2"  # the long paragraph was split
    assert ids[-1] == "p2-c1"                       # the short one is still one passage


@pytest.mark.parametrize("max_chars, overlap", [(0, 0), (100, 100), (100, -1)])
def test_bad_sizes_are_rejected(max_chars, overlap):
    with pytest.raises(ValueError):
        split_long("text", max_chars=max_chars, overlap=overlap)
