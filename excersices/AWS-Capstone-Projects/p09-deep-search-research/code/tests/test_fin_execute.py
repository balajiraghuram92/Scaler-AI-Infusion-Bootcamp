"""Waves: independent tasks run together, dependants wait, a failed tool is recorded (not raised), and the clock stops a run."""
import json
from dataclasses import replace

import pytest
from pydantic import ValidationError

from app.fin.execute import execute_plan
from app.fin.models import FinancePlan, SubTask, TaskStatus
from app.fin.ratelimit import CallCap
from tests.fin_fakes import FakeFilings, FakeMetrics, FakeNews, ManualClock, load_fixture, make_ctx

QUESTION = "Compare NVIDIA, AMD and Intel."
COMPARE = "NVIDIA leads on growth; AMD and Intel trail."
DRAFT = "Memo draft quoting 60922.0 for NVIDIA."


def _plan() -> FinancePlan:
    return FinancePlan(question=QUESTION, sub_tasks=load_fixture("fin_plan.json")["sub_tasks"])


def test_all_seven_tasks_run_in_waves_and_every_tool_is_called_once_per_company():
    metrics, filings, news = FakeMetrics(), FakeFilings(), FakeNews()
    ctx = make_ctx([COMPARE, DRAFT], metrics=metrics, filings=filings, news=news)
    plan = _plan()

    results, notes = execute_plan(plan, ctx)

    assert sorted(results) == [1, 2, 3, 4, 5, 6, 7]
    assert sorted(metrics.calls) == ["AMD", "INTC", "NVDA"]
    assert sorted(filings.calls) == ["AMD", "INTC", "NVDA"]
    assert len(news.queries) == 1
    assert notes == []
    assert all(task.status == TaskStatus.COMPLETED for task in plan.sub_tasks)


def test_metrics_result_is_a_json_form_that_the_validator_can_read():
    ctx = make_ctx([COMPARE, DRAFT])
    results, _ = execute_plan(_plan(), ctx)
    form = json.loads(results[1])
    assert form["ticker"] == "NVDA"
    assert form["fiscal_year"] == 2024


def test_a_failed_tool_is_recorded_as_failed_and_its_dependants_never_run():
    plan = _plan()
    metrics = FakeMetrics(failures={"AMD": 99})  # down all day
    ctx = make_ctx([COMPARE, DRAFT], metrics=metrics)

    results, _ = execute_plan(plan, ctx)

    by_id = {task.id: task for task in plan.sub_tasks}
    assert by_id[2].status == TaskStatus.FAILED
    assert results[2] == "ERROR: RuntimeError"  # the exception type only, never the message
    assert by_id[6].status == TaskStatus.PENDING  # waits for task 2, so it never ran
    assert by_id[7].status == TaskStatus.PENDING
    assert 6 not in results and 7 not in results


def test_the_clock_stops_the_run_before_the_next_wave():
    clock = ManualClock()
    plan = _plan()
    ctx = make_ctx([COMPARE, DRAFT], clock=clock, timeout_s=60.0)
    clock.advance(120.0)  # already past the limit when the run starts

    results, notes = execute_plan(plan, ctx)

    assert results == {}
    assert any("wall-clock" in note for note in notes)
    assert all(task.status == TaskStatus.PENDING for task in plan.sub_tasks)


def test_a_thinking_task_gets_the_earlier_results_in_its_prompt():
    ctx = make_ctx([COMPARE, DRAFT])
    results, _ = execute_plan(_plan(), ctx)
    assert results[6] == COMPARE
    assert results[7] == DRAFT


def test_the_tool_call_cap_refuses_calls_before_any_request_is_sent():
    metrics, filings, news = FakeMetrics(), FakeFilings(), FakeNews()
    ctx = replace(make_ctx([COMPARE, DRAFT], metrics=metrics, filings=filings, news=news), calls=CallCap(max_calls=2))

    results, _ = execute_plan(_plan(), ctx)

    assert ctx.calls.used == 2
    assert len(metrics.calls) + len(filings.calls) + len(news.queries) == 2  # only admitted calls reached a provider
    assert "ERROR: ToolCapReached" in results.values()


def test_the_planner_ticker_names_the_company_when_the_text_does_not():
    plan = FinancePlan(
        question=QUESTION,
        sub_tasks=[SubTask(id=1, description="Fetch metrics for the company that sells Radeon GPUs",
                           data_sources=["financial_api"], ticker="AMD")],
    )
    metrics = FakeMetrics()
    results, _ = execute_plan(plan, make_ctx([COMPARE], metrics=metrics))
    assert metrics.calls == ["AMD"]
    assert plan.sub_tasks[0].status == TaskStatus.COMPLETED


def test_a_ticker_outside_this_runs_companies_fails_the_task_without_a_call():
    plan = FinancePlan(
        question=QUESTION,
        sub_tasks=[SubTask(id=1, description="Fetch Tesla metrics", data_sources=["financial_api"], ticker="TSLA")],
    )
    metrics = FakeMetrics()
    results, _ = execute_plan(plan, make_ctx([COMPARE], metrics=metrics))
    assert results[1] == "ERROR: ValueError"
    assert metrics.calls == []


@pytest.mark.parametrize("ticker", ["amd", "BRK.B", "TOOLONGX"])
def test_a_ticker_must_be_one_to_five_upper_case_letters(ticker):
    with pytest.raises(ValidationError):
        SubTask(id=1, description="Fetch metrics", data_sources=["financial_api"], ticker=ticker)
