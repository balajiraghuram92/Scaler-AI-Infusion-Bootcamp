"""The figure gate checks numbers written as words by value. The single word 'one' is a pronoun and is not checked."""

from app.evaluation.figures import unsupported_figures


def test_a_word_number_matches_its_digits_in_the_context():
    assert unsupported_figures("Close within two business days.", ["Close within 2 business days"]) == []


def test_a_word_number_the_context_does_not_contain_is_reported():
    assert unsupported_figures("Close within two days.", ["Close within 3 days"]) == ["two"]


def test_compound_words_are_read_as_one_value():
    assert unsupported_figures("Retain for twenty-one days.", ["retain for 21 days"]) == []
    assert unsupported_figures("Retain for twenty one days.", ["retain for 21 days"]) == []
    assert unsupported_figures("Retain for twenty-one days.", ["retain for 20 days"]) == ["twenty-one"]


def test_the_pronoun_one_and_words_inside_other_words_are_not_checked():
    assert unsupported_figures("One of the policies applies.", []) == []
    assert unsupported_figures("The tenant pays rent.", []) == []


def test_a_word_number_in_the_context_supports_a_digit_in_the_answer():
    assert unsupported_figures("Two days apply.", ["The policy says two days."]) == []
    assert unsupported_figures("The limit is 2.", ["The policy says two days."]) == []
