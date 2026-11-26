"""The LLM reply contract: JSON text in, Pydantic out. Bad replies raise ValueError. Offline."""

import pytest

from app.narrative import LLMAnalystJSON, parse_json_text


def test_parses_plain_json():
    out = parse_json_text('{"narrative": "Sound margins.", "key_points": ["ROE 15 percent"]}', LLMAnalystJSON)
    assert out.key_points == ["ROE 15 percent"]


def test_strips_a_markdown_code_fence():
    text = '```json\n{"narrative": "Sound margins.", "key_points": ["ROE 15 percent"]}\n```'
    assert parse_json_text(text, LLMAnalystJSON).narrative == "Sound margins."


def test_rejects_prose_instead_of_json():
    with pytest.raises(ValueError):
        parse_json_text("Sure! Here is my analysis.", LLMAnalystJSON)


def test_rejects_an_empty_key_point_list():
    with pytest.raises(ValueError):
        parse_json_text('{"narrative": "Sound.", "key_points": []}', LLMAnalystJSON)
