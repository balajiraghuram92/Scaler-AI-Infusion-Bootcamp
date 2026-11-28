"""Model routing (ADR-013): extraction and plan review go to the small model, the planner and the narrative to the strong one.
get_small_llm falls back to the strong model's name when no small name is set. Offline: the factory only builds the client,
and the run uses scripted fakes."""
import asyncio
import dataclasses

import pytest

from app.core.llminfo import get_llm, get_small_llm
from app.run import run_research
from tests.fakes import KeyedFakeChatModel, make_deps
from tests.loaders import load_replies


def _settings(monkeypatch, small: str | None) -> None:
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.invalid/anthropic")
    monkeypatch.setenv("AZURE_API_KEY", "test-key-not-real")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "strong-test-model")
    if small is None:
        monkeypatch.delenv("AZURE_HAIKU_SMALL_MODEL_NAME", raising=False)
    else:
        monkeypatch.setenv("AZURE_HAIKU_SMALL_MODEL_NAME", small)


def test_the_small_model_uses_its_own_name_when_one_is_set(monkeypatch):
    _settings(monkeypatch, small="small-test-model")
    assert get_small_llm().model == "small-test-model"
    assert get_llm().model == "strong-test-model"


def test_the_small_model_falls_back_to_the_strong_name_when_unset(monkeypatch):
    _settings(monkeypatch, small=None)
    assert get_small_llm().model == "strong-test-model"


def test_the_small_model_fails_fast_without_a_key(monkeypatch):
    _settings(monkeypatch, small="small-test-model")
    monkeypatch.delenv("AZURE_API_KEY", raising=False)
    with pytest.raises(ValueError) as caught:
        get_small_llm()
    assert "AZURE_API_KEY" in str(caught.value)


def test_extraction_and_plan_review_go_to_the_small_model_and_planner_and_narrative_to_the_strong_one(brief):
    strong = KeyedFakeChatModel(replies=load_replies())
    small = KeyedFakeChatModel(replies=load_replies())
    deps = dataclasses.replace(make_deps(), llm=strong, cheap_llm=small)
    asyncio.run(run_research(brief, deps))
    assert small.recorded and strong.recorded
    assert all("[EXTRACT]" in p or "[PLAN_REVIEW]" in p for p in small.recorded)
    assert all("[PLAN]" in p or "[NARRATE]" in p for p in strong.recorded)
    assert any("[EXTRACT]" in p for p in small.recorded)
    assert any("[NARRATE]" in p for p in strong.recorded)
