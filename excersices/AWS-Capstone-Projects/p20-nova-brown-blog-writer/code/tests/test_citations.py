"""Citation check: uncited paragraphs fail, unknown ids fail, headings and diagrams are not body paragraphs. Phase 5."""

from __future__ import annotations

import asyncio

from app.graph import run_blog
from app.tools.citations import check_citations, split_body_paragraphs
from tests.fakes import (
    DRAFT_UNCITED_SECOND,
    PLAN_1,
    PLAN_2,
    PLAN_3,
    REVIEW_PASS,
    TOPIC,
    load_brief,
    make_deps,
)

IDS = {"S1", "S2"}


def test_clean_draft_passes():
    report = check_citations("First claim [S1].\n\nSecond claim [S2].", IDS)
    assert report.ok is True
    assert report.uncited_paragraphs == []


def test_uncited_paragraph_fails_and_is_reported_by_index():
    report = check_citations("First claim [S1].\n\nSecond claim with no tag.", IDS)
    assert report.ok is False
    assert report.uncited_paragraphs == [2]


def test_unknown_source_id_fails():
    report = check_citations("A claim [S9].", IDS)
    assert report.ok is False
    assert report.unknown_ids == ["S9"]


def test_headings_are_not_body_paragraphs_and_empty_draft_fails():
    assert split_body_paragraphs("# Title\n\nBody [S1].") == ["Body [S1]."]
    assert check_citations("# Title only", IDS).ok is False


def test_fenced_diagram_with_blank_lines_is_not_a_body_paragraph():
    draft = "Claim [S1].\n\n```mermaid\ngraph TD\n\nA-->B\n```\n\nSecond claim [S2]."
    assert len(split_body_paragraphs(draft)) == 2
    assert check_citations(draft, IDS).ok is True


def test_graph_marks_citation_failed_when_a_paragraph_is_uncited():
    deps, _, _ = make_deps([PLAN_1, PLAN_2, PLAN_3, DRAFT_UNCITED_SECOND, REVIEW_PASS])

    result = asyncio.run(run_blog(deps, TOPIC, load_brief()))

    assert result.status == "citation_failed"
    assert result.citations is not None
    assert result.citations.uncited_paragraphs == [2]
