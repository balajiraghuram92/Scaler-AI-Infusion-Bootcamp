"""get_llm fails fast on missing settings and builds a chat model when settings exist. No network."""

import pytest
from langchain_anthropic import ChatAnthropic

from bots.finance_agent.core.llminfo import get_llm


def test_missing_settings_fail_fast(monkeypatch):
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_API_KEY", "AZURE_HAIKU_MODEL_NAME"):
        monkeypatch.setenv(name, "")
    with pytest.raises(ValueError, match="AZURE_API_KEY"):
        get_llm()


def test_configured_settings_build_a_chat_model(monkeypatch):
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.invalid/anthropic/v1/messages")
    monkeypatch.setenv("AZURE_API_KEY", "offline-test-value")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "offline-test-model")
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)
    assert isinstance(get_llm(max_tokens=100), ChatAnthropic)


def test_default_timeout_and_retries_are_set(monkeypatch):
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.invalid/anthropic")
    monkeypatch.setenv("AZURE_API_KEY", "offline-test-value")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "offline-test-model")
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)
    llm = get_llm()
    assert llm.default_request_timeout == 60.0  # ChatAnthropic field alias "timeout"
    assert llm.max_retries == 2


@pytest.mark.parametrize("bad", ["abc", "0", "-3"])
def test_bad_timeout_fails_fast(monkeypatch, bad):
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.invalid/anthropic")
    monkeypatch.setenv("AZURE_API_KEY", "offline-test-value")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "offline-test-model")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", bad)
    with pytest.raises(ValueError, match="LLM_TIMEOUT_SECONDS"):
        get_llm()
