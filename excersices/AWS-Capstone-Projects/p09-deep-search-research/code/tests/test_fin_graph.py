"""Finance plan as a dependency graph: waves, and the rules the plan must pass before anything runs."""
import pytest
from pydantic import ValidationError

from app.fin.models import FinancePlan, MAX_TASKS, SubTask
from app.fin.waves import waves_of
from tests.fin_fakes import load_fixture


def _plan_dict(**overrides) -> dict:
    return {"question": "q", "sub_tasks": load_fixture("fin_plan.json")["sub_tasks"], **overrides}


def test_site_plan_runs_in_three_waves():
    plan = FinancePlan.model_validate(_plan_dict())
    waves = waves_of({task.id: task.dependencies for task in plan.sub_tasks})
    assert waves == [[1, 2, 3, 4, 5], [6], [7]]


def test_cycle_is_rejected():
    tasks = [
        {"id": 1, "description": "a", "dependencies": [2]},
        {"id": 2, "description": "b", "dependencies": [1]},
    ]
    with pytest.raises(ValidationError, match="cycle"):
        FinancePlan(question="q", sub_tasks=tasks)


def test_unknown_dependency_is_rejected():
    tasks = [{"id": 1, "description": "a", "dependencies": [9]}]
    with pytest.raises(ValidationError, match="unknown task"):
        FinancePlan(question="q", sub_tasks=tasks)


def test_self_dependency_and_duplicate_ids_are_rejected():
    with pytest.raises(ValidationError, match="itself"):
        FinancePlan(question="q", sub_tasks=[{"id": 1, "description": "a", "dependencies": [1]}])
    with pytest.raises(ValidationError, match="unique"):
        FinancePlan(
            question="q",
            sub_tasks=[{"id": 1, "description": "a"}, {"id": 1, "description": "b"}],
        )


def test_more_than_seven_tasks_is_rejected():
    tasks = [{"id": n, "description": f"task {n}"} for n in range(1, MAX_TASKS + 2)]
    with pytest.raises(ValidationError):
        FinancePlan(question="q", sub_tasks=tasks)


def test_unknown_data_source_and_extra_field_are_rejected():
    with pytest.raises(ValidationError):
        SubTask(id=1, description="a", data_sources=["twitter"])
    with pytest.raises(ValidationError):
        SubTask(id=1, description="a", budget=5)  # the model must not set budgets


def test_waves_of_a_single_task_is_one_wave():
    assert waves_of({1: []}) == [[1]]
