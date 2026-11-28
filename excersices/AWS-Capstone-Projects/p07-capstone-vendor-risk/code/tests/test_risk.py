"""Risk level and the approval need, as pure Python: no graph, no model. Requirement ids and check ids are fictional."""

from datetime import date

from app.graph.risk import compute_risk
from app.schemas import Finding, VendorCheck

AS_OF = date(2026, 11, 26)
MUST = {"R1", "R2"}


def _finding(requirement_id: str, verdict: str) -> Finding:
    return Finding(requirement_id=requirement_id, verdict=verdict)


def _check(check_id: str, verdict: str) -> VendorCheck:
    return VendorCheck(check_id=check_id, question="A fictional question?", verdict=verdict, as_of=AS_OF)


def test_all_met_and_verified_is_low_and_needs_no_approval():
    findings = [_finding("R1", "met"), _finding("R2", "met")]
    assert compute_risk(findings, MUST, [_check("c1", "verified")], None) == ("low", False)


def test_a_must_have_not_met_is_high():
    assert compute_risk([_finding("R1", "met"), _finding("R2", "not_met")], MUST, [], None) == ("high", True)


def test_a_contradicted_check_is_high_even_when_findings_are_met():
    findings = [_finding("R1", "met"), _finding("R2", "met")]
    assert compute_risk(findings, MUST, [_check("c1", "contradicted")], None) == ("high", True)


def test_an_unknown_must_have_is_medium():
    assert compute_risk([_finding("R1", "met"), _finding("R2", "unknown")], MUST, [], None) == ("medium", True)


def test_a_missing_must_have_finding_is_medium():
    assert compute_risk([_finding("R1", "met")], MUST, [], None) == ("medium", True)


def test_an_unknown_check_is_medium():
    findings = [_finding("R1", "met"), _finding("R2", "met")]
    checks = [_check("c1", "verified"), _check("c2", "unknown")]
    assert compute_risk(findings, MUST, checks, None) == ("medium", True)


def test_a_budget_stop_needs_approval_even_when_the_level_is_low():
    findings = [_finding("R1", "met"), _finding("R2", "met")]
    assert compute_risk(findings, MUST, [_check("c1", "verified")], "search cap") == ("low", True)


def test_a_finding_outside_the_must_have_set_does_not_change_the_level():
    findings = [_finding("R1", "met"), _finding("R2", "met"), _finding("R9", "not_met")]
    assert compute_risk(findings, MUST, [], None) == ("low", False)
