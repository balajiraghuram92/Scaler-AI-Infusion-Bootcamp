"""Deterministic citation check: it flags unsupported claims, unknown ids and missing citations."""

from app.graph.citations import find_citation_problems
from app.graph.schemas import Claim, DraftAnswer
from tests.helpers import CLAIM_OVERTIME, fixture_passages

MIN_COVERAGE = 0.6


def _evidence():
    return [p for p in fixture_passages() if p.passage_id in {"p2-c1", "p2-c2"}]


def test_supported_claim_has_no_problems():
    draft = DraftAnswer(claims=[Claim(text=CLAIM_OVERTIME, cites=["p2-c1"])])

    assert find_citation_problems(draft, _evidence(), MIN_COVERAGE) == []


def test_unsupported_claim_is_flagged():
    # The handbook says nothing about helmets being included with a membership.
    draft = DraftAnswer(
        claims=[Claim(text="Helmets are included with every membership.", cites=["p2-c1"])]
    )

    problems = find_citation_problems(draft, _evidence(), MIN_COVERAGE)

    assert len(problems) == 1
    assert "not supported by p2-c1" in problems[0]


def test_citation_to_a_passage_that_was_not_retrieved_is_flagged():
    draft = DraftAnswer(claims=[Claim(text=CLAIM_OVERTIME, cites=["p9-c9"])])

    problems = find_citation_problems(draft, _evidence(), MIN_COVERAGE)

    assert problems == ["claim 1 cites unknown id p9-c9"]


def test_claim_without_a_citation_is_flagged():
    draft = DraftAnswer(claims=[Claim(text=CLAIM_OVERTIME, cites=[])])

    assert find_citation_problems(draft, _evidence(), MIN_COVERAGE) == ["claim 1 has no citation"]


def test_unreadable_draft_and_empty_draft_are_flagged():
    assert find_citation_problems(None, _evidence(), MIN_COVERAGE) == ["draft could not be read"]
    empty = find_citation_problems(DraftAnswer(), _evidence(), MIN_COVERAGE)
    assert empty == ["no claims: the passages were not used"]
