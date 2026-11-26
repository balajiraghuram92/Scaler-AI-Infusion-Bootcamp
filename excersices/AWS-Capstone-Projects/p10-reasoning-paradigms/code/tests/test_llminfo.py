"""get_llm fails fast before any network call."""

import pytest

from app.core.llminfo import get_llm


def test_get_llm_fails_fast_without_config(monkeypatch) -> None:
    for name in ("AZURE_API_KEY", "AZURE_HAIKU_ENDPOINT", "AZURE_HAIKU_MODEL_NAME"):
        monkeypatch.setenv(name, "")
    with pytest.raises(ValueError, match="AZURE_HAIKU_ENDPOINT"):
        get_llm()


def test_get_llm_rejects_non_positive_max_tokens() -> None:
    with pytest.raises(ValueError, match="max_tokens"):
        get_llm(max_tokens=0)
