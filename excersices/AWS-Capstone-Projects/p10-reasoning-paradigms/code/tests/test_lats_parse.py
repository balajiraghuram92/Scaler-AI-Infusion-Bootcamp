"""LATS reply parsers: they return safe defaults, never crash, and refuse bad trims."""

from app.lats.parse import parse_lesson, parse_proposals, parse_score


def test_proposals_are_read_from_a_fenced_array() -> None:
    text = '```json\n[{"positions": ["NVDA", "MSFT"], "percent_each": 8.0, "rationale": "x"}]\n```'
    assert parse_proposals(text)[0]["positions"] == ["NVDA", "MSFT"]


def test_bad_trims_are_dropped() -> None:
    text = (
        '[{"positions": [], "percent_each": 5}, '  # no names
        '{"positions": "NVDA", "percent_each": 5}, '  # names must be a list
        '{"positions": ["NVDA"], "percent_each": 0}, '  # zero is not a trim
        '{"positions": ["NVDA"], "percent_each": 150}, '  # above 100 is refused
        '{"positions": ["NVDA"], "percent_each": true}, '  # a boolean is not a number
        '{"positions": ["AMD"], "percent_each": 2.5}]'
    )
    assert [p["positions"] for p in parse_proposals(text)] == [["AMD"]]


def test_unreadable_proposals_give_an_empty_list() -> None:
    assert parse_proposals("I would trim some tech names.") == []


def test_score_is_clamped_and_defaults_to_one() -> None:
    assert parse_score("Fine.\nSCORE: 7") == 7
    assert parse_score("SCORE: 14") == 10
    assert parse_score("SCORE: 0") == 1
    assert parse_score("no score given") == 1


def test_lesson_is_read_and_absent_lesson_is_none() -> None:
    assert parse_lesson("LESSON: When a trim is short, add a name.") == "When a trim is short, add a name."
    assert parse_lesson("Here is a thought, no lesson.") is None
