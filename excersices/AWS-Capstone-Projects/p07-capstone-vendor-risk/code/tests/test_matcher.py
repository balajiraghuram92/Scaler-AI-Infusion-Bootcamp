"""Rule matcher tests: all yes gives met, any no gives not_met, a missing control gives unknown. Offline, no model."""

import json
from pathlib import Path

from app.matcher.rules import match_requirement
from app.schemas import Requirement

FIXTURE = Path(__file__).parent / "fixtures" / "requirements.json"


def _requirements() -> list[Requirement]:
    return [Requirement.model_validate(row) for row in json.loads(FIXTURE.read_text(encoding="utf-8"))]


def _req(requirement_id: str) -> Requirement:
    return next(r for r in _requirements() if r.requirement_id == requirement_id)


def test_all_controls_yes_gives_met():
    finding = match_requirement(_req("REQ-01"), {"tls": "yes", "encrypt": "yes"})
    assert finding.verdict == "met"
    assert finding.citations == []


def test_any_no_gives_not_met():
    assert match_requirement(_req("REQ-01"), {"tls": "yes", "encrypt": "no"}).verdict == "not_met"


def test_no_wins_even_when_another_control_is_missing():
    assert match_requirement(_req("REQ-01"), {"tls": "no"}).verdict == "not_met"


def test_missing_control_gives_unknown():
    finding = match_requirement(_req("REQ-01"), {"tls": "yes"})
    assert finding.verdict == "unknown"
    assert "encrypt" in finding.rationale


def test_requirement_without_controls_is_unknown():
    bare = Requirement(requirement_id="REQ-X", text="No controls listed", category="misc")
    assert match_requirement(bare, {"anything": "yes"}).verdict == "unknown"


def test_fixture_has_eight_unique_requirements_with_controls():
    reqs = _requirements()
    assert len(reqs) == 8
    assert len({r.requirement_id for r in reqs}) == 8
    assert all(r.controls for r in reqs)
