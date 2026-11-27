"""P1. Planner pure functions: JSON parses into DiligencePlan, fences are accepted, prose and duplicate ids are rejected,
checks are grounded in the brief, capped, and numbered by position. No model call and no graph run here."""
import json

import pytest

from app.graph.plan import PlanError, cap_checks, ground_checks, parse_plan, renumber, value_in_brief

FIVE_CHECKS = {
    "checks": [
        {"id": f"c{i}", "key": f"extra_check_{i}", "description": f"Is extra check number {i} true for NimbusPay?", "asserted_value": "final authorisation"}
        for i in range(1, 8)
    ]
}


def test_valid_json_parses_into_the_plan_model():
    plan = parse_plan(json.dumps(FIVE_CHECKS))
    assert [c.id for c in plan.checks][:2] == ["c1", "c2"]


def test_fenced_json_is_accepted():
    raw = "```json\n" + json.dumps(FIVE_CHECKS) + "\n```"
    assert len(parse_plan(raw).checks) == 7


def test_prose_is_rejected():
    with pytest.raises(PlanError):
        parse_plan("Sure. I would check the licence and the fees.")


def test_duplicate_check_ids_are_rejected():
    duplicated = {"checks": [FIVE_CHECKS["checks"][0], FIVE_CHECKS["checks"][0]]}
    with pytest.raises(PlanError):
        parse_plan(json.dumps(duplicated))


def test_cap_keeps_the_first_five_and_says_so():
    checks = parse_plan(json.dumps(FIVE_CHECKS)).checks
    kept, notes = cap_checks(checks, 5)
    assert len(kept) == 5
    assert notes == ["planner proposed 7 checks; kept the 5 with the highest priority"]


def test_value_match_is_whole_word_and_ignores_case():
    assert value_in_brief("none", "There were no incidents: None were reported.")
    assert not value_in_brief("none", "The partner is nonetheless licensed.")
    assert value_in_brief("1.5%", "the per-transaction fee is 1.5%;")
    assert not value_in_brief("2.0%", "the per-transaction fee is 1.5%;")


def test_a_check_whose_value_is_not_in_the_brief_is_dropped():
    brief = "Our file says the fee is 1.5%."
    parsed = parse_plan(json.dumps({"checks": [
        {"id": "c1", "key": "fee_rate", "description": "What fee does NimbusPay charge today?", "asserted_value": "1.5%"},
        {"id": "c2", "key": "fee_rate", "description": "What fee did NimbusPay charge in 2024?", "asserted_value": "2.0%"},
    ]}))
    kept, notes = ground_checks(parsed.checks, brief)
    assert [c.id for c in kept] == ["c1"]
    assert notes == ["planner check dropped: asserted value not in the brief (c2)"]


def test_check_ids_are_renumbered_by_position_not_by_the_model():
    checks = parse_plan(json.dumps({"checks": [
        {"id": "c7", "key": "ceo", "description": "Who runs NimbusPay today?", "asserted_value": "Rohit Mehra"},
        {"id": "c3", "key": "uptime", "description": "What uptime did NimbusPay measure?", "asserted_value": "99.95%"},
    ]})).checks
    assert [c.id for c in renumber(checks)] == ["c1", "c2"]
