"""Harness: a perfect fake scores 1.0, one broken paradigm is isolated, the table carries the reference-price note."""

import pytest

from app.harness import format_table, run_all
from app.paradigms import PARADIGMS
from tests.fakes import EXPECTED_CALLS, ProviderDown, scripted, script_for


def test_perfect_fake_scores_one_on_every_paradigm(task, key, prices) -> None:
    rows = run_all(task, key, lambda name: scripted(script_for(name, key)), prices)
    assert [row.result.paradigm for row in rows] == list(PARADIGMS)
    assert all(row.score.total == 1.0 for row in rows)
    assert {row.result.paradigm: row.result.llm_calls for row in rows} == EXPECTED_CALLS


def test_one_broken_paradigm_does_not_hide_the_rest(task, key, prices) -> None:
    def model_for(name: str):
        return ProviderDown() if name == "react" else scripted(script_for(name, key))

    rows = {row.result.paradigm: row for row in run_all(task, key, model_for, prices)}
    assert len(rows) == len(PARADIGMS)  # nine paradigms in the registry, not a hardcoded count
    assert rows["react"].result.answer is None
    assert rows["react"].result.steps[0].startswith("error: RuntimeError")
    assert rows["direct"].score.total == 1.0
    assert "react: error: RuntimeError" in format_table(list(rows.values()), prices)


def test_missing_model_config_stops_the_run(task, key, prices) -> None:
    def model_for(name: str):
        raise ValueError("LLM endpoint, model name or API key is missing.")

    with pytest.raises(ValueError, match="missing"):
        run_all(task, key, model_for, prices)


def test_costs_are_non_negative_decimals_from_the_config(task, key, prices) -> None:
    rows = run_all(task, key, lambda name: scripted(script_for(name, key)), prices)
    assert all(row.cost >= 0 for row in rows)


def test_table_lists_every_paradigm_and_the_reference_price_note(task, key, prices) -> None:
    rows = run_all(task, key, lambda name: scripted(script_for(name, key)), prices)
    table = format_table(rows, prices)
    for name in PARADIGMS:
        assert name in table
    assert "REFERENCE PRICES" in table
    assert "in_est" in table and "ESTIMATES" in table
