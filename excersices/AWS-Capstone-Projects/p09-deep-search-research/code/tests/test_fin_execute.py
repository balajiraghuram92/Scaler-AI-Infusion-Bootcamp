"""Waves: independent tasks run together, dependants wait, a failed tool is recorded (not raised), and the clock stops a run."""
import json

from app.fin.execute import execute_plan
from app.fin.models import FinancePlan, TaskStatus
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
