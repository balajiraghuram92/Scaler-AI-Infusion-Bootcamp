"""One retry per analyst, and the fixture's scripted narratives pass the number check. Offline: scripted replies."""

import asyncio
import json

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from app.analysts import ANALYSTS, analyst_report
from app.numbercheck import allowed_values, unmatched
from app.retry import backoff_delays
from app.risk import STRESS_REVENUE_FALL
from app.schemas import CompanyFinancials


def _state(payload: dict) -> dict:
    return {"financials": CompanyFinancials.model_validate(payload), "input_error": None}


def test_a_bad_json_reply_is_retried_once_and_the_retry_can_succeed(company_payload, scripted_replies):
    fake = GenericFakeChatModel(messages=iter(["Sure! Here is my analysis.", scripted_replies["ratio_analyst"]]))
    report = asyncio.run(analyst_report(ANALYSTS[0], _state(company_payload), fake))
    assert report.status == "ok"


def test_a_number_the_metrics_do_not_hold_fails_the_report_after_the_retry(company_payload, scripted_replies):
    bad = scripted_replies["ratio_analyst"].replace("40 percent", "45 percent")  # 40 is the gross margin
    fake = GenericFakeChatModel(messages=iter([bad, bad]))
    report = asyncio.run(analyst_report(ANALYSTS[0], _state(company_payload), fake))
    assert report.status == "error"
    assert report.error == "narrative number not in the metrics: 45"


def test_a_number_error_on_the_first_call_is_fixed_by_the_retry(company_payload, scripted_replies):
    bad = scripted_replies["ratio_analyst"].replace("40 percent", "45 percent")
    fake = GenericFakeChatModel(messages=iter([bad, scripted_replies["ratio_analyst"]]))
    report = asyncio.run(analyst_report(ANALYSTS[0], _state(company_payload), fake))
    assert report.status == "ok"
    assert "40 percent" in report.narrative


def test_the_scripted_fixture_narratives_pass_the_number_check(company_payload, scripted_replies):
    # Every number in the scripted analyst replies must be one the Python metrics hold (or a rule number).
    financials = CompanyFinancials.model_validate(company_payload)
    years = [y.fiscal_year for y in financials.years]
    for spec in ANALYSTS:
        metrics = spec.compute(financials)
        allowed = allowed_values(metrics, years, [STRESS_REVENUE_FALL * 100])
        reply = json.loads(scripted_replies[spec.role])
        text = " ".join([reply["narrative"], *reply["key_points"]])
        assert unmatched(text, allowed) == [], spec.role


def test_backoff_doubles_each_retry_and_has_no_pause_after_the_last_attempt():
    assert backoff_delays(1) == []
    assert backoff_delays(2, base=1.0) == [1.0]
    assert backoff_delays(4, base=0.5) == [0.5, 1.0, 2.0]
    with pytest.raises(ValueError):
        backoff_delays(0)
    with pytest.raises(ValueError):
        backoff_delays(2, base=-1)


def test_the_retry_waits_the_backoff_pause_before_the_second_call(company_payload, scripted_replies, monkeypatch):
    monkeypatch.setattr("app.retry.BACKOFF_BASE_SECONDS", 1.0)  # the conftest sets 0; this test wants the real pause
    waits: list[float] = []

    async def record(seconds: float) -> None:
        waits.append(seconds)

    bad = "Sure! Here is my analysis."
    fake = GenericFakeChatModel(messages=iter([bad, scripted_replies["ratio_analyst"]]))
    report = asyncio.run(analyst_report(ANALYSTS[0], _state(company_payload), fake, sleep=record))
    assert report.status == "ok"
    assert waits == [1.0]  # one retry, so one pause of base x 2^0
