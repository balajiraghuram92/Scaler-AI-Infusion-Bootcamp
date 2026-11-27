"""Validator rules: errors block, warnings travel, gaps trigger a re-plan. Plain Python only."""
from decimal import Decimal

from app.fin.models import CompanyMetrics, FinancePlan, TaskStatus
from app.fin.validate import validate_research
from tests.fin_fakes import load_fixture, nvda_metrics


def _plan(all_completed: bool = True) -> FinancePlan:
    plan = FinancePlan(question="q", sub_tasks=load_fixture("fin_plan.json")["sub_tasks"])
    if all_completed:
        for task in plan.sub_tasks:
            task.status = TaskStatus.COMPLETED
    return plan


def _metrics(ticker: str = "NVDA", **fields) -> CompanyMetrics:
    return CompanyMetrics(ticker=ticker, fiscal_year=2024, year_end_month=1, **fields)


def _results(*forms: CompanyMetrics) -> dict[int, str]:
    results = {1: forms[0].model_dump_json()}
    for n, form in enumerate(forms[1:], start=2):
        results[n] = form.model_dump_json()
    return results


def test_a_clean_run_is_valid():
    results = _results(nvda_metrics(), _metrics("AMD", gross_margin=Decimal("46.1"), operating_margin=Decimal("10.5")),
                       _metrics("INTC", gross_margin=Decimal("41.5"), operating_margin=Decimal("12.0")))
    result = validate_research(_plan(), results, ["NVDA", "AMD", "INTC"])
    assert result.is_valid is True
    assert result.errors == [] and result.gaps == []


def test_impossible_gross_margin_is_an_error():
    results = _results(_metrics("NVDA", gross_margin=Decimal("727.0")))
    result = validate_research(_plan(), results, ["NVDA"])
    assert result.is_valid is False
    assert result.errors == ["NVDA: gross margin 727.0% is impossible"]


def test_operating_margin_above_gross_margin_is_an_error():
    results = _results(_metrics("INTC", gross_margin=Decimal("41.5"), operating_margin=Decimal("48.0")))
    result = validate_research(_plan(), results, ["INTC"])
    assert result.errors == ["INTC: operating margin is above gross margin"]


def test_extreme_pe_and_growth_are_warnings_that_do_not_block():
    results = _results(_metrics("AMD", pe_ratio=Decimal("195.3"), revenue_growth=Decimal("1259.0")))
    result = validate_research(_plan(), results, ["AMD"])
    assert result.is_valid is True
    assert len(result.warnings) == 2


def test_a_failed_task_is_a_gap_and_its_dependants_stay_pending():
    plan = _plan(all_completed=False)
    plan.sub_tasks[1].status = TaskStatus.FAILED  # Fetch AMD
    results = _results(nvda_metrics(), _metrics("INTC"))
    result = validate_research(plan, results, ["NVDA", "AMD", "INTC"])
    assert any(gap.startswith("Task 2 failed") for gap in result.gaps)
    assert any(gap.startswith("Task 6 pending") for gap in result.gaps)
    assert "Missing data for AMD" in result.gaps


def test_a_ticker_named_in_an_error_message_does_not_count_as_covered():
    # The site's trap: "AMD" appears in an error text (a URL with ?ticker=AMD). Only a parsed metrics form counts.
    results = {1: "ERROR: RuntimeError (https://api.example.test/prices?ticker=AMD)", 2: "AMD is growing."}
    result = validate_research(_plan(all_completed=True), results, ["AMD"])
    assert result.gaps == ["Missing data for AMD"]
    assert result.is_valid is False


def test_news_text_mentioning_a_ticker_is_not_coverage():
    results = {2: "Reuters (https://reuters.com/x)\nAMD and NVIDIA lead the AI-chip market."}
    result = validate_research(_plan(), results, ["AMD"])
    assert result.gaps == ["Missing data for AMD"]
