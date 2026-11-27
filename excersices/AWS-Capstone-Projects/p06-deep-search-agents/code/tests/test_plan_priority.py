"""P10. Plan lens and priority. The planner may give a lens and a priority. When the cap cuts the plan, the high-priority checks
are kept first, ties keep the model's order, and ids are numbered after the new order."""
import json

import pytest

from app.graph.plan import PlanError, cap_checks, parse_plan, renumber


def _check(i: int, priority: str = "medium", lens: str = "claim") -> dict:
    return {
        "id": f"c{i}",
        "key": f"key_{i}_x",
        "description": f"Question number {i} about NimbusPay?",
        "asserted_value": "final authorisation",
        "lens": lens,
        "priority": priority,
    }


def test_lens_and_priority_take_their_defaults_when_the_model_omits_them():
    plain = {"id": "c1", "key": "ceo_name", "description": "Who runs NimbusPay today?", "asserted_value": "Ananya Rao"}
    check = parse_plan(json.dumps({"checks": [plain]})).checks[0]
    assert (check.lens, check.priority) == ("claim", "medium")


def test_an_unknown_lens_is_rejected():
    with pytest.raises(PlanError):
        parse_plan(json.dumps({"checks": [_check(1, lens="vibes")]}))


def test_an_unknown_priority_is_rejected():
    with pytest.raises(PlanError):
        parse_plan(json.dumps({"checks": [_check(1, priority="urgent")]}))


def test_the_cap_keeps_the_high_priority_checks_first():
    checks = parse_plan(json.dumps({"checks": [
        _check(1, "low"), _check(2, "low"), _check(3, "low"),
        _check(4, "high"), _check(5, "medium"), _check(6, "high"),
    ]})).checks
    kept, notes = cap_checks(checks, 3)
    assert [c.key for c in kept] == ["key_4_x", "key_6_x", "key_5_x"]
    assert notes == ["planner proposed 6 checks; kept the 3 with the highest priority"]


def test_ties_keep_the_models_order():
    checks = parse_plan(json.dumps({"checks": [_check(1), _check(2), _check(3)]})).checks
    kept, _ = cap_checks(checks, 2)
    assert [c.key for c in kept] == ["key_1_x", "key_2_x"]


def test_ids_are_numbered_after_the_priority_order():
    checks = parse_plan(json.dumps({"checks": [_check(1, "low"), _check(2, "high"), _check(3, "high")]})).checks
    kept, _ = cap_checks(checks, 3)
    numbered = renumber(kept)
    assert [(c.id, c.key) for c in numbered] == [("c1", "key_2_x"), ("c2", "key_3_x"), ("c3", "key_1_x")]
