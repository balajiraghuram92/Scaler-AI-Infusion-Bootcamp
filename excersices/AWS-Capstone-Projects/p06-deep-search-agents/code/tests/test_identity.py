"""P3. Identity gate: the official domain is a full match, a look-alike scores zero, a page about another city scores zero
(28 Nov decision, ADR-006), and a page below the gate is rejected."""
from app.checks.identity import IDENTITY_GATE, identity_score, is_identity_match

from app.config import load_entity
from app.config import DEFAULT_ENTITY

ENTITY = load_entity(DEFAULT_ENTITY)


def test_the_official_domain_is_a_full_match():
    assert identity_score("https://nimbuspay.example/about", "anything", ENTITY, "nimbuspay.example") == 1.0


def test_a_look_alike_domain_scores_zero_whatever_else_matches():
    text = "NimbusPay, the Bengaluru payment gateway in India."
    assert identity_score("https://nimbuspay-uk.example/about", text, ENTITY, "nimbuspay-uk.example") == 0.0


def test_the_uk_company_page_is_rejected_by_the_look_alike_name():
    text = "About Nimbus Pay Ltd. Daniel Hughes is Chief Executive of Nimbus Pay Ltd. A payroll company in London."
    score = identity_score("https://example-payroll.example/about", text, ENTITY, "example-payroll.example")
    assert score == 0.0
    assert not is_identity_match(score)


def test_name_and_city_alone_pass_the_gate():
    text = "NimbusPay runs a Bengaluru office."
    score = identity_score("https://bizdaily.example/x", text, ENTITY, "bizdaily.example")
    assert score == 0.5
    assert is_identity_match(score) and IDENTITY_GATE == 0.5


def test_a_page_about_another_city_is_rejected():
    """28 Nov decision (ADR-006): same name and industry in another city is another company, so the score is zero."""
    text = "NimbusPay of Mumbai, a payment gateway."
    assert identity_score("https://bizdaily.example/x", text, ENTITY, "bizdaily.example") == 0.0
    assert not is_identity_match(identity_score("https://bizdaily.example/x", text, ENTITY, "bizdaily.example"))


def test_a_page_naming_both_cities_is_rejected_too():
    text = "NimbusPay runs a Bengaluru office and a Mumbai branch."
    assert identity_score("https://bizdaily.example/x", text, ENTITY, "bizdaily.example") == 0.0


def test_a_city_name_inside_another_word_does_not_count():
    text = "NimbusPay runs a Bengaluru office. The word Punement is unrelated."
    assert identity_score("https://bizdaily.example/x", text, ENTITY, "bizdaily.example") == 0.5
