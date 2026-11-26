"""Load the fictional earnings-week fixture. Split it into the Task the paradigms see and the AnswerKey the scorer uses."""

import json
from pathlib import Path

from app.core.schemas import AnswerKey, Fixture, Task


def load_fixture(path: Path) -> Fixture:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"fixture not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"fixture is not valid JSON: {path}") from exc
    fixture = Fixture.model_validate(raw)
    _check_consistency(fixture)
    return fixture


def to_task(fixture: Fixture) -> Task:
    """Build the paradigm input. The answer key is deliberately left out."""
    return Task(question=fixture.question, policy=fixture.policy, companies=fixture.companies)


def answer_key(fixture: Fixture) -> AnswerKey:
    return fixture.answer_key


def _check_consistency(fixture: Fixture) -> None:
    ids = [company.company_id for company in fixture.companies]
    key_ids = [cid for group in fixture.answer_key.ranking for cid in group]
    if len(set(ids)) != len(ids):
        raise ValueError("fixture has a duplicate company_id")
    if sorted(ids) != sorted(key_ids):
        raise ValueError("answer key ranking must list every company_id exactly once")
    if set(fixture.answer_key.calls) != set(ids):
        raise ValueError("answer key calls must cover every company_id")
