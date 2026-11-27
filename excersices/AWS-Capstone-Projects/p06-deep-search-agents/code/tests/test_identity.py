"""P3. Identity gate: the official domain is a full match, a look-alike scores zero, and a page below the gate is rejected."""
from app.checks.identity import IDENTITY_GATE, identity_score, is_identity_match
import pytest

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


@pytest.mark.xfail(
    strict=True,
    reason="Known gap (ADR-006): name + industry = 0.5 passes the gate; a page naming another city is not yet penalised",
)
def test_a_page_about_another_city_is_rejected():
    text = "NimbusPay of Mumbai, a payment gateway."
    assert not is_identity_match(identity_score("https://bizdaily.example/x", text, ENTITY, "bizdaily.example"))
