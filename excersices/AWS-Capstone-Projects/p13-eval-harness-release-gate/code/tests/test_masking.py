"""Masking: identifiers never reach logs or trace attributes in readable form.
Tracer and runner imports sit inside the tracer test (Phase 3 runner, Phase 7 tracer)."""
import json
import logging

from app.observability.masking import MaskingFilter, mask_applicant_id, mask_text
from tests.helpers import CLEAN_RATIONALE, build_test_graph, fake_llm, load_fixture_cases, make_meter


def test_mask_text_hashes_ids_and_redacts_email_and_document_numbers():
    masked = mask_text("applicant APL-000123 doc P1234567 mail a.b@example.com")
    assert masked == f"applicant {mask_applicant_id('APL-000123')} doc [redacted] mail [redacted]"


def test_applicant_reference_is_stable_and_not_the_raw_id():
    ref = mask_applicant_id("APL-000123")
    assert ref == mask_applicant_id("APL-000123")
    assert ref.startswith("case_") and "APL-000123" not in ref


def test_log_masks_identifiers_before_they_are_written(caplog):
    caplog.handler.addFilter(MaskingFilter())
    with caplog.at_level(logging.INFO):
        logging.getLogger("kyc.test").info("applicant APL-000123 doc P1234567 mail person@example.com")
    assert "APL-000123" not in caplog.text
    assert "P1234567" not in caplog.text
    assert "person@example.com" not in caplog.text
    assert mask_applicant_id("APL-000123") in caplog.text


def test_tracer_receives_only_the_masked_reference():
    from app.eval.resilience import RetryPolicy  # Phase 4 module
    from app.eval.runner import run_cases  # Phase 3 module
    from app.observability.tracer import AppInsightsTracer  # Phase 7 module

    tracer = AppInsightsTracer("test-only-connection-string")
    run_cases(
        load_fixture_cases()[:2], build_test_graph(fake_llm(CLEAN_RATIONALE)),
        meter=make_meter(), retry=RetryPolicy(), tracer=tracer, sleep=lambda seconds: None,
    )
    assert len(tracer.spans) == 2
    assert "APL-0000" not in json.dumps(tracer.spans)
    assert all(span["attributes"]["case_ref"].startswith("case_") for span in tracer.spans)
