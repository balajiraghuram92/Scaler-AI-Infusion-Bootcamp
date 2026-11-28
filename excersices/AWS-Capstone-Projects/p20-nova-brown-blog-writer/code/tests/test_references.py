"""Numbered references (scope row S66): [S#] becomes [n] by first appearance, and a References list matches. Offline."""

from __future__ import annotations

from app.core.schemas import TrustedSource
from app.tools.references import cited_ids_in_order, number_citations

SOURCES = [
    TrustedSource(id="S1", url="https://trusted-labs.example/a", title="Report A (fictional)"),
    TrustedSource(id="S2", url="https://gov-stats.example/b", title=""),
    TrustedSource(id="S3", url="https://trusted-labs.example/c", title="Unused source (fictional)"),
]


def test_numbers_follow_first_appearance_and_a_repeat_keeps_its_number():
    draft = "Second claim [S2].\n\nThen the first [S1], and again [S2]."
    text = number_citations(draft, SOURCES)

    assert text.startswith("Second claim [1].\n\nThen the first [2], and again [1].")
    assert text.endswith(
        "## References\n\n1. https://gov-stats.example/b. https://gov-stats.example/b\n"
        "2. Report A (fictional). https://trusted-labs.example/a\n"
    ), "a source without a title is listed by its URL"


def test_uncited_source_is_not_listed_and_the_numbers_have_no_gaps():
    text = number_citations("Only [S1] here.", SOURCES)
    assert "Unused source" not in text
    assert text.endswith("## References\n\n1. Report A (fictional). https://trusted-labs.example/a\n")


def test_unknown_id_stays_as_written_and_is_not_listed():
    text = number_citations("Known [S1] and unknown [S9].", SOURCES)
    assert text.startswith("Known [1] and unknown [S9].")
    assert "S9" not in text.split("## References")[1]


def test_fenced_block_is_left_alone():
    draft = "Claim [S1].\n\n```mermaid\ngraph TD\nA[S1] --> B[S2]\n```\n\nSecond [S2]."
    text = number_citations(draft, SOURCES)
    assert "A[S1] --> B[S2]" in text, "a diagram label that looks like a marker is not renumbered"
    assert "Claim [1]." in text and "Second [2]." in text


def test_no_citations_means_the_draft_is_returned_unchanged():
    draft = "A claim with no tag."
    assert number_citations(draft, SOURCES) == draft


def test_cited_ids_in_order_skips_fenced_blocks():
    assert cited_ids_in_order("[S2] then [S1]\n\n```\n[S3]\n```\n\n[S2]") == ["S2", "S1"]
