"""Planner: JSON parses into DiligencePlan, fences are accepted, prose and duplicate ids are rejected.
Code then grounds asserted values in the brief, caps the checks at five, and numbers them by position."""
import asyncio
import json

import pytest

from app.graph.plan import PlanError, cap_checks, parse_plan, value_in_brief
from app.run import run_research
from tests.fakes import make_deps

SEVEN_CHECKS = {
    "checks": [
        {
            "id": f"c{i}",
            "key": f"extra_check_{i}",
            "description": f"Is extra check number {i} true for Cobalt Remit Ltd?",
            "asserted_value": "active",
        }
        for i in range(1, 8)
    ]
}


def test_valid_json_parses_into_the_plan_model():
    plan = parse_plan(json.dumps(SEVEN_CHECKS))
    assert [c.id for c in plan.checks][:2] == ["c1", "c2"]


def test_fenced_json_is_accepted():
    raw = "```json\n" + json.dumps(SEVEN_CHECKS) + "\n```"
    assert len(parse_plan(raw).checks) == 7


def test_prose_is_rejected():
    with pytest.raises(PlanError):
        parse_plan("Sure. I would check the licence and the fees.")


def test_duplicate_check_ids_are_rejected():
    duplicated = {"checks": [SEVEN_CHECKS["checks"][0], SEVEN_CHECKS["checks"][0]]}
    with pytest.raises(PlanError):
        parse_plan(json.dumps(duplicated))


def test_cap_keeps_the_first_five_and_says_so():
    checks = parse_plan(json.dumps(SEVEN_CHECKS)).checks
    kept, notes = cap_checks(checks, 5)
    assert len(kept) == 5
    assert notes == ["planner proposed 7 checks; kept the first 5"]


def test_value_match_is_whole_word_and_ignores_case():
    assert value_in_brief("none", "There were no incidents: None were reported.")
    assert not value_in_brief("none", "The partner is nonetheless active.")
    assert value_in_brief("1.5%", "the per-transaction fee is 1.5%;")
    assert not value_in_brief("2.0%", "the per-transaction fee is 1.5%;")


def test_run_never_searches_more_than_five_checks(brief):
    deps = make_deps(replies={"[PLAN]": SEVEN_CHECKS})
    result = asyncio.run(run_research(brief, deps))
    assert len(deps.search.calls) == 5
    assert len(result.verdicts) == 5
    assert "planner proposed 7 checks; kept the first 5" in result.budget_notes
    assert result.status == "stopped_early"


def test_prose_plan_fails_the_run_before_any_search(brief):
    deps = make_deps(replies={"[PLAN]": "I would split this into licence and fees."})
    result = asyncio.run(run_research(brief, deps))
    assert result.status == "failed"
    assert deps.search.calls == []
    assert result.verdicts == []


def test_a_check_whose_value_is_not_in_the_brief_is_dropped(brief):
    plan = {
        "checks": [
            {"id": "c1", "key": "licence_status", "description": "Does Cobalt Remit Ltd hold a current payment licence?", "asserted_value": "active"},
            {"id": "c2", "key": "fee_rate", "description": "What is the fee charged by Cobalt Remit Ltd?", "asserted_value": "2.0%"},
        ]
    }
    deps = make_deps(replies={"[PLAN]": plan})
    result = asyncio.run(run_research(brief, deps))
    assert [v.check_id for v in result.verdicts] == ["c1"]
    assert "planner check dropped: asserted value not in the brief (c2)" in result.budget_notes
    assert result.status == "complete"


def test_check_ids_are_numbered_by_position_not_by_the_model(brief):
    plan = {
        "checks": [
            {"id": "c7", "key": "licence_status", "description": "Does Cobalt Remit Ltd hold a current payment licence?", "asserted_value": "active"},
            {"id": "c3", "key": "incident_2026", "description": "Did Cobalt Remit Ltd report any payment incidents in 2026?", "asserted_value": "none"},
        ]
    }
    deps = make_deps(replies={"[PLAN]": plan})
    result = asyncio.run(run_research(brief, deps))
    assert [v.check_id for v in result.verdicts] == ["c1", "c2"]


def test_a_plan_with_no_grounded_check_fails_the_run(brief):
    plan = {
        "checks": [
            {"id": "c1", "key": "fee_rate", "description": "What is the fee charged by Cobalt Remit Ltd?", "asserted_value": "2.0%"},
        ]
    }
    deps = make_deps(replies={"[PLAN]": plan})
    result = asyncio.run(run_research(brief, deps))
    assert result.status == "failed"
    assert deps.search.calls == []
