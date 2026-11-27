"""The eight rule types, the outcome rule and the gold cases. A claim never gives PASS. Unknown is never a pass."""

import pytest

from datetime import date

from app.site.assess import compute_outcome
from app.site.data import load_gold, load_requirements
from app.site.rules import (approved_for_tier, certification_valid, evaluate, no_unresolved_incident,
                            region_includes, retention_within, value_known)
from app.site.scorecard import run_case
from app.site.types import RequirementResult
from tests.site_helpers import facts_by_field, fact

REQS = {r.clause: r for r in load_requirements()}
GOLD = load_gold()["assessments"]


def _result(verdict: str, severity: str = "blocking") -> RequirementResult:
    return RequirementResult(clause="X-1.1", title="t", severity=severity, verdict=verdict, reason="r")


@pytest.mark.parametrize("case", GOLD, ids=lambda c: c["case_id"])
def test_gold_case_matches_every_verdict(case):
    result = run_case(case, load_requirements())
    predicted = {r.clause: r.verdict for r in result.results}
    assert predicted == case["expected_verdicts"]


@pytest.mark.parametrize("case", GOLD, ids=lambda c: c["case_id"])
def test_gold_case_matches_the_outcome(case):
    assert run_case(case, load_requirements()).outcome == case["expected_outcome"]


def test_a_blocking_fail_is_blocked():
    assert compute_outcome([_result("PASS"), _result("FAIL")]) == "BLOCKED"


def test_an_advisory_fail_is_conditional_not_blocked():
    assert compute_outcome([_result("PASS"), _result("FAIL", severity="advisory")]) == "CONDITIONAL"


def test_unknown_is_conditional_never_ready():
    assert compute_outcome([_result("PASS"), _result("UNKNOWN")]) == "CONDITIONAL"


def test_all_pass_is_ready():
    assert compute_outcome([_result("PASS"), _result("NOT_APPLICABLE")]) == "READY"


def test_claimed_only_evidence_never_passes():
    result = value_known(REQS["SEC-7.1"], facts_by_field(fact("sso.supported", "yes", evidence="claimed")),
                         None, "T3")
    assert result.verdict == "NEEDS_REVIEW"


def test_a_report_older_than_twelve_months_needs_review():
    facts = facts_by_field(fact("cert.soc2_type2.status", "held"),
                           fact("cert.soc2_type2.report_date", "2024-01-01"))
    result = certification_valid(REQS["SEC-4.2"], facts, date(2026, 11, 27), "T3")
    assert result.verdict == "NEEDS_REVIEW"


def test_a_planned_region_is_a_fail():
    facts = facts_by_field(fact("data_storage.planned", "India"), fact("data_storage.available", "US"))
    result = region_includes(REQS["DP-3.1"], facts, None, "T3")
    assert result.verdict == "FAIL"


def test_incident_without_post_mortem_fails_and_with_one_needs_review():

    today = date(2026, 11, 27)
    bad = facts_by_field(fact("incident.2026-07", "major; no post-mortem published", source="qd-03"))
    good = facts_by_field(fact("incident.2025-04", "major; post-mortem published", source="ll-05"))
    assert no_unresolved_incident(REQS["SEC-9.3"], bad, today, "T3").verdict == "FAIL"
    assert no_unresolved_incident(REQS["SEC-9.3"], good, today, "T3").verdict == "NEEDS_REVIEW"


def test_retention_over_the_limit_fails():
    result = retention_within(REQS["DP-5.4"], facts_by_field(fact("retention.customer_data_days", "730")), None, "T3")
    assert result.verdict == "FAIL"


def test_listing_for_t2_passes_at_t2_and_needs_review_at_t3():
    listing = facts_by_field(fact("vendor_list.listing", "T2 only", source="policy://approved-vendor-list"))
    assert approved_for_tier(REQS["PROC-1.1"], listing, None, "T2").verdict == "PASS"
    assert approved_for_tier(REQS["PROC-1.1"], listing, None, "T3").verdict == "NEEDS_REVIEW"


def test_no_listing_on_file_is_unknown():
    assert approved_for_tier(REQS["PROC-1.1"], {}, None, "T3").verdict == "UNKNOWN"


def test_evaluate_dispatches_on_the_rule_name():
    assert evaluate(REQS["DP-5.4"], {}, None, "T3").verdict == "UNKNOWN"
