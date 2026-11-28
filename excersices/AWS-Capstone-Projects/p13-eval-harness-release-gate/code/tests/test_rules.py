"""Rule checks at their boundaries. Dates are fixed to AS_OF, so results never depend on today's date."""
from datetime import date

from app.kyc.rules import (
    age_on,
    check_address,
    check_age,
    check_document_expiry,
    check_sanctions,
    normalize_text,
    run_rules,
)
from app.kyc.schemas import Applicant
from tests.helpers import AS_OF, load_fixture_sanctions


def make_applicant(**overrides) -> Applicant:
    base = {
        "applicant_id": "APL-000900",
        "full_name": "Test Person",
        "date_of_birth": "1990-01-01",
        "document_number": "P9000000",
        "document_expiry": "2030-01-01",
        "declared_address": "1 Test Road Nowhere",
        "document_address": "1 Test Road Nowhere",
    }
    base.update(overrides)
    return Applicant.model_validate(base)


def test_age_is_18_on_the_birthday():
    assert age_on(date(2008, 11, 26), AS_OF) == 18
    assert check_age(make_applicant(date_of_birth="2008-11-26"), AS_OF).status == "pass"


def test_age_17_the_day_before_the_18th_birthday_fails():
    finding = check_age(make_applicant(date_of_birth="2008-11-27"), AS_OF)
    assert finding.status == "fail"
    assert "age 17" in finding.evidence


def test_document_expiring_on_the_as_of_day_still_passes():
    assert check_document_expiry(make_applicant(document_expiry="2026-11-26"), AS_OF).status == "pass"


def test_expired_document_is_a_review_not_a_fail():
    assert check_document_expiry(make_applicant(document_expiry="2026-11-25"), AS_OF).status == "review"


def test_exact_sanctions_match_after_normalisation_is_a_fail():
    finding = check_sanctions(make_applicant(full_name="vera  QUORUM"), load_fixture_sanctions())
    assert finding.status == "fail"
    assert "SL-1001" in finding.evidence


def test_near_sanctions_match_is_a_review():
    finding = check_sanctions(make_applicant(full_name="Vera Quorem"), load_fixture_sanctions())
    assert finding.status == "review"


def test_unrelated_name_passes_sanctions():
    assert check_sanctions(make_applicant(full_name="Ananya Rao"), load_fixture_sanctions()).status == "pass"


def test_address_match_ignores_case_and_punctuation():
    applicant = make_applicant(
        declared_address="22 Cedar Avenue Leeds LS1 4AB",
        document_address="22 cedar avenue, leeds LS1 4AB",
    )
    assert check_address(applicant).status == "pass"


def test_address_mismatch_is_a_review():
    applicant = make_applicant(declared_address="9 Olive Grove Amman", document_address="9 Olive Groove Amman")
    assert check_address(applicant).status == "review"


def test_normalize_text_turns_hyphens_into_spaces():
    assert normalize_text("Tobias Ferrant-Lind") == "tobias ferrant lind"


def test_clean_applicant_has_no_fail_or_review():
    findings = run_rules(make_applicant(), as_of=AS_OF, sanctions=load_fixture_sanctions())
    assert [f.status for f in findings] == ["pass", "pass", "pass", "pass"]


def test_normalize_text_folds_accents_to_base_letters():
    assert normalize_text("José García") == "jose garcia"
    assert normalize_text("Zoë Müller") == "zoe muller"


def test_accented_sanctioned_name_is_a_fail_when_typed_with_its_accents():
    finding = check_sanctions(make_applicant(full_name="Ángel Gutiérrez Ñúñez"), load_fixture_sanctions())
    assert finding.status == "fail"
    assert "SL-1005" in finding.evidence


def test_sanctioned_name_typed_without_accents_is_a_fail():
    # Bug fixed in Phase 1 (fix pass 27 Nov): the old regex turned each accent into a space, so this scored
    # about 0.84 against the accented entry, below the 0.88 review line, and passed.
    finding = check_sanctions(make_applicant(full_name="Angel Gutierrez Nunez"), load_fixture_sanctions())
    assert finding.status == "fail"
    assert "SL-1005" in finding.evidence


def test_one_letter_off_an_accent_free_sanctioned_name_is_a_review():
    finding = check_sanctions(make_applicant(full_name="Angel Gutierez Nunez"), load_fixture_sanctions())
    assert finding.status == "review"


def test_accented_clean_name_does_not_match_sanctions():
    assert check_sanctions(make_applicant(full_name="Zoë Müller"), load_fixture_sanctions()).status == "pass"
