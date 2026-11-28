"""F1: the research question is 1 to 500 characters, checked before any model or search call. Phase 0 imports only schemas."""
import pytest

from app.schemas import MAX_QUESTION_CHARS, check_question


def test_question_at_the_limit_is_accepted_and_stripped():
    text = "  " + "a" * MAX_QUESTION_CHARS + "  "
    assert check_question(text) == "a" * MAX_QUESTION_CHARS


def test_question_one_character_over_the_limit_is_rejected():
    with pytest.raises(ValueError, match="limit is 500"):
        check_question("a" * (MAX_QUESTION_CHARS + 1))


def test_empty_or_blank_question_is_rejected():
    with pytest.raises(ValueError, match="empty"):
        check_question("   ")
