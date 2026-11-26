"""Parsing model text: reasoning blocks and fences are stripped, bad output fails the right way."""

import pytest

from app.graph.parsing import parse_grade, parse_model, parse_route
from app.graph.schemas import DraftAnswer, YesNoGrade


def test_think_block_and_code_fence_are_removed_before_parsing():
    raw = '<think>maybe {"verdict": "no"}</think>\n```json\n{"verdict": "yes", "reason": "ok"}\n```'

    assert parse_model(raw, YesNoGrade).verdict == "yes"


def test_json_wrapped_in_prose_is_still_read():
    raw = 'Here is my answer: {"claims": []} Hope that helps.'

    assert parse_model(raw, DraftAnswer).claims == []


def test_wrong_shape_is_a_value_error():
    with pytest.raises(ValueError, match="does not match YesNoGrade"):
        parse_model('{"verdict": "maybe"}', YesNoGrade)


def test_text_without_json_is_a_value_error():
    with pytest.raises(ValueError, match="no JSON object"):
        parse_model("the answer is yes", YesNoGrade)


def test_unreadable_route_defaults_to_the_handbook():
    assert parse_route("I think the web").route == "pdf"


def test_unreadable_grade_fails_closed_to_no():
    assert parse_grade("sure!").verdict == "no"
