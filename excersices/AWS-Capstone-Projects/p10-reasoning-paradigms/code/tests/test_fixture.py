"""Fixture integrity, and the boundary that keeps the answer key out of Task."""

import json
from pathlib import Path

import pytest

from app.core.fixture import load_fixture, to_task
from app.core.schemas import Task

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "earnings_week.json"


def test_fixture_is_fictional_with_five_companies(fixture_data) -> None:
    assert fixture_data.fictional is True
    assert len(fixture_data.companies) == 5


def test_key_has_the_tie_group_we_expect(fixture_data) -> None:
    assert ["MRDK", "TQNL"] in fixture_data.answer_key.ranking


def test_task_type_has_no_answer_key() -> None:
    assert "answer_key" not in Task.model_fields


def test_to_task_drops_the_key(fixture_data) -> None:
    task = to_task(fixture_data)
    assert not hasattr(task, "answer_key")
    assert len(task.companies) == 5


def test_key_must_cover_every_company(tmp_path) -> None:
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    del raw["answer_key"]["calls"]["KSTQ"]
    path = tmp_path / "broken.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="cover every company_id"):
        load_fixture(path)
