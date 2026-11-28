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


def _configure(monkeypatch) -> None:
    monkeypatch.setenv("AZURE_API_KEY", "test-key-not-real")
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.invalid")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "test-model")


def test_top_p_and_top_k_are_passed_through(monkeypatch) -> None:
    _configure(monkeypatch)
    model = get_llm(temperature=None, top_p=0.9, top_k=40)
    assert model.top_p == 0.9 and model.top_k == 40


def test_top_p_with_temperature_is_refused(monkeypatch) -> None:
    _configure(monkeypatch)  # the default temperature is 0.0, so top_p alone is not allowed either
    with pytest.raises(ValueError, match="not both"):
        get_llm(top_p=0.9)


def test_top_p_and_top_k_out_of_range_are_refused(monkeypatch) -> None:
    _configure(monkeypatch)
    with pytest.raises(ValueError, match="top_p"):
        get_llm(temperature=None, top_p=1.5)
    with pytest.raises(ValueError, match="top_k"):
        get_llm(temperature=None, top_k=0)
