"""get_llm fails fast on missing settings and builds a chat model when settings exist. No network."""

import pytest
from langchain_anthropic import ChatAnthropic

from app.core.llminfo import get_llm


def test_missing_settings_fail_fast(monkeypatch):
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_API_KEY", "AZURE_HAIKU_MODEL_NAME"):
        monkeypatch.setenv(name, "")
    with pytest.raises(ValueError, match="AZURE_API_KEY"):
        get_llm()


def test_configured_settings_build_a_chat_model(monkeypatch):
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.invalid/anthropic/v1/messages")
    monkeypatch.setenv("AZURE_API_KEY", "offline-test-value")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "offline-test-model")
    assert isinstance(get_llm(max_tokens=100), ChatAnthropic)
