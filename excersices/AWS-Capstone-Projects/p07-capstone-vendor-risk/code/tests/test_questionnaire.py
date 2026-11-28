"""Questionnaire draft tests: cited findings are drafted from their quotes, the rest need evidence. Offline, no model."""

import json
from pathlib import Path

from app.questionnaire.draft import draft_questionnaire
from app.schemas import Citation, Finding, Requirement

FIXTURE = Path(__file__).parent / "fixtures" / "requirements.json"
QUOTE = "We encrypt customer data in transit using TLS 1.2 or later."
CITED = Finding(
    requirement_id="REQ-01",
    verdict="met",
    citations=[Citation(source_url="policy://data-protection#2", quote=QUOTE)],
    rationale="Policy clause 3.2.",
)
UNCITED = Finding(requirement_id="REQ-01", verdict="met", rationale="Controls answered yes.")
ORPHAN = Finding(
    requirement_id="REQ-99",
    verdict="met",
    citations=[Citation(source_url="policy://data-protection#2", quote=QUOTE)],
)


def _requirements() -> list[Requirement]:
    return [Requirement.model_validate(row) for row in json.loads(FIXTURE.read_text(encoding="utf-8"))]


def test_cited_finding_is_drafted_from_its_quote():
    [item] = draft_questionnaire([CITED], _requirements())
    assert item.status == "drafted"
    assert item.draft_answer == QUOTE
    assert item.requirement_id == "REQ-01"
    assert "Vendor encrypts customer data in transit" in item.question


def test_uncited_finding_needs_evidence():
    [item] = draft_questionnaire([UNCITED], _requirements())
    assert item.status == "needs_evidence"
    assert item.draft_answer == ""


def test_finding_with_no_matching_requirement_does_not_crash():
    [item] = draft_questionnaire([ORPHAN], _requirements())
    assert item.status == "needs_evidence"
    assert "REQ-99" in item.question


def test_same_input_gives_same_drafts():
    findings = [CITED, UNCITED, ORPHAN]
    assert draft_questionnaire(findings, _requirements()) == draft_questionnaire(findings, _requirements())
