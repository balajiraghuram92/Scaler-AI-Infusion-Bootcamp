"""get_llm fails fast before any network call, and checks its temperature range."""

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


def test_temperature_outside_zero_to_one_is_refused(monkeypatch) -> None:
    monkeypatch.setenv("AZURE_API_KEY", "test-key-not-real")
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.invalid")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "test-model")
    with pytest.raises(ValueError, match="temperature"):
        get_llm(temperature=1.5)


def test_sampling_temperature_is_passed_through(monkeypatch) -> None:
    monkeypatch.setenv("AZURE_API_KEY", "test-key-not-real")
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.invalid")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "test-model")
    assert get_llm(temperature=0.8).temperature == 0.8
