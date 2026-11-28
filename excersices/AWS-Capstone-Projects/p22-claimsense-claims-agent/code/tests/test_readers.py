"""Document reading interface: partial reads merge into MotorFacts; two documents that disagree raise, not overwrite."""

from datetime import date
from decimal import Decimal

import pytest

from app.domain.extract import ExtractionError
from app.domain.readers import read_motor_facts
from tests.fakes import FakeDocumentReader

CLAIM_FORM = {
    "claimant_name": "Ananya Rao", "claim_reg": "KA-03-MN-4521", "loss_date": "2026-10-21",
    "loss_time": "18:40", "intimation_date": "2026-10-22", "licence_valid_till": "2030-01-01",
    "fir_filed": False, "witness_available": True, "garage_id": "G03", "garage_estimate": "20700.00",
}
SURVEY = {
    "survey_lines": [{"description": "Front bumper", "category": "plastic_rubber", "amount": "6500.00"}],
    "surveyor_cause_consistent": True,
}
DOCS = [{"doc_id": "CF"}, {"doc_id": "SR"}]


def read(scripted: dict[str, dict], docs=DOCS):
    return read_motor_facts(FakeDocumentReader(scripted), docs)


def test_two_partial_reads_merge_into_one_motor_facts() -> None:
    facts = read({"CF": CLAIM_FORM, "SR": SURVEY})
    assert facts.fir_date is None
    assert facts.survey_lines[0].amount == Decimal("6500.00")
    assert facts.loss_date == date(2026, 10, 21)


def test_documents_that_disagree_on_a_field_raise_and_do_not_overwrite() -> None:
    with pytest.raises(ExtractionError, match="disagree on loss_date"):
        read({"CF": CLAIM_FORM, "SR": dict(SURVEY, loss_date="2026-10-22")})


def test_fir_date_is_its_own_field_so_a_mismatch_is_a_fraud_signal_not_an_error() -> None:
    docs = [{"doc_id": "CF"}, {"doc_id": "SR"}, {"doc_id": "FIR"}]
    facts = read({"CF": CLAIM_FORM, "SR": SURVEY, "FIR": {"fir_date": "2026-10-25"}}, docs)
    assert facts.fir_date == date(2026, 10, 25)  # kept, so the fraud rule can compare it with loss_date


def test_missing_required_field_raises_extraction_error() -> None:
    incomplete = {key: value for key, value in CLAIM_FORM.items() if key != "garage_id"}
    with pytest.raises(ExtractionError, match="missing or malformed"):
        read({"CF": incomplete, "SR": SURVEY})


def test_loss_time_outside_24_hours_is_refused() -> None:
    with pytest.raises(ExtractionError):
        read({"CF": dict(CLAIM_FORM, loss_time="25:00"), "SR": SURVEY})
