"""Config fails fast with ValueError, and the API key never enters Settings."""

import pytest

from app.config import load_settings
from app.core.llminfo import get_llm

GOOD_ENV = {
    "DATABASE_URL": "sqlite:///unused.db",
    "LLM_PROVIDER": "openai",
    "LLM_BASE_URL": "https://example.invalid/v1",
    "LLM_API_KEY": "test-key-not-real",
    "LLM_MODEL": "fake-model",
}


def test_missing_required_settings_fail_fast():
    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_settings({})


def test_zero_daily_cap_is_rejected():
    env = {**GOOD_ENV, "DAILY_LLM_CAP_PAISE": "0"}
    with pytest.raises(ValueError, match="DAILY_LLM_CAP_PAISE"):
        load_settings(env)


def test_non_numeric_price_is_rejected():
    env = {**GOOD_ENV, "PRICE_INPUT_PAISE_PER_1K": "nine"}
    with pytest.raises(ValueError, match="PRICE_INPUT_PAISE_PER_1K"):
        load_settings(env)


def test_api_key_is_not_held_in_settings():
    settings = load_settings(GOOD_ENV)
    assert "test-key-not-real" not in repr(settings)


def test_reviewer_ids_are_parsed_from_a_list():
    settings = load_settings({**GOOD_ENV, "REVIEWER_IDS": "rev-a, rev-b ,"})
    assert settings.reviewer_ids == frozenset({"rev-a", "rev-b"})


def test_get_llm_fails_fast_without_config(monkeypatch):
    for name in ("LLM_PROVIDER", "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.setenv(name, "")
    with pytest.raises(ValueError, match="LLM config missing"):
        get_llm()


def test_unknown_provider_is_rejected(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mystery")
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", "test-key-not-real")
    monkeypatch.setenv("LLM_MODEL", "fake-model")
    with pytest.raises(ValueError, match="Unknown LLM_PROVIDER"):
        get_llm()
