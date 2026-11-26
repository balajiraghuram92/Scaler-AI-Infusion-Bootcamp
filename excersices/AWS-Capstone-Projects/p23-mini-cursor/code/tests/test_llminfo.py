"""get_llm(): fails fast on missing config. Offline: constructing a chat model makes no network call."""

from __future__ import annotations

import pytest
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

from app.core.llminfo import get_llm

GOOD = {
    "MINI_CURSOR_LLM_PROVIDER": "anthropic",
    "MINI_CURSOR_LLM_MODEL": "sample-model",
    "MINI_CURSOR_LLM_BASE_URL": "https://example.invalid",
    "MINI_CURSOR_LLM_API_KEY": "sample-key",
}


def _set_env(monkeypatch: pytest.MonkeyPatch, overrides: dict[str, str]) -> None:
    for name, value in {**GOOD, **overrides}.items():
        monkeypatch.setenv(name, value)


@pytest.mark.parametrize("name", list(GOOD))
def test_missing_value_fails_fast(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    _set_env(monkeypatch, {name: ""})
    with pytest.raises(ValueError, match=name):
        get_llm()


def test_unknown_provider_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch, {"MINI_CURSOR_LLM_PROVIDER": "bogus"})
    with pytest.raises(ValueError, match="MINI_CURSOR_LLM_PROVIDER"):
        get_llm()


def test_anthropic_provider_builds_chat_anthropic(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch, {})
    assert isinstance(get_llm(), ChatAnthropic)


def test_openai_compatible_provider_builds_chat_openai(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(monkeypatch, {"MINI_CURSOR_LLM_PROVIDER": "openai_compatible"})
    assert isinstance(get_llm(), ChatOpenAI)
