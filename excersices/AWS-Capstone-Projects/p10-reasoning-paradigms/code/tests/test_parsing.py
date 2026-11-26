"""JSON extraction and validation of model text. Model output is untrusted."""

from app.core.parsing import find_json_object, parse_answer
from tests.fakes import perfect_answer


def test_parse_answer_reads_fenced_json(key) -> None:
    text = "Here is the answer:\n```json\n" + perfect_answer(key) + "\n```"
    answer = parse_answer(text)
    assert answer is not None
    assert answer.ranking[0] == "QBRX"


def test_parse_answer_rejects_bad_shape() -> None:
    assert parse_answer('{"ranking": "QBRX", "calls": {}}') is None


def test_parse_answer_rejects_unknown_call_word() -> None:
    assert parse_answer('{"ranking": ["A"], "calls": {"A": "Buy"}}') is None


def test_call_words_are_normalised() -> None:
    answer = parse_answer('{"ranking": ["A"], "calls": {"A": "overweight"}}')
    assert answer is not None
    assert answer.calls == {"A": "Overweight"}


def test_find_json_object_skips_broken_braces() -> None:
    text = 'noise { not json } then {"thought": "ok"}'
    assert find_json_object(text, ("thought",)) == {"thought": "ok"}


def test_find_json_object_needs_the_required_keys() -> None:
    assert find_json_object('{"other": 1}', ("thought",)) is None


def test_find_json_object_survives_deep_nesting() -> None:
    # Nested past the recursion limit: skipped as unreadable, never raised.
    assert find_json_object('{"a":' * 2000, ("thought",)) is None
