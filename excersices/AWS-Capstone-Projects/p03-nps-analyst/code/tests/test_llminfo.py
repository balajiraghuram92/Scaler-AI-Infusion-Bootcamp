"""get_llm: fail fast on missing config, and a per-request timeout and retry policy. Offline: no request is sent."""

import pytest

from app.core.llminfo import get_llm

GOOD_ENV = {
    "AZURE_HAIKU_ENDPOINT": "https://example.invalid/anthropic",  # test placeholder, never called
    "AZURE_API_KEY": "test-key",
    "AZURE_HAIKU_MODEL_NAME": "test-haiku",
}


def set_env(monkeypatch: pytest.MonkeyPatch, **extra: str) -> None:
    for name, value in GOOD_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)
    for name, value in extra.items():
        monkeypatch.setenv(name, value)


def test_missing_config_fails_fast_and_names_the_variables(monkeypatch: pytest.MonkeyPatch):
    for name in GOOD_ENV:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="AZURE_HAIKU_ENDPOINT"):
        get_llm()


def test_default_timeout_and_retries_are_set(monkeypatch: pytest.MonkeyPatch):
    set_env(monkeypatch)
    llm = get_llm()
    assert llm.default_request_timeout == 60.0  # ChatAnthropic field alias "timeout"
    assert llm.max_retries == 2


def test_timeout_can_be_overridden_from_the_environment(monkeypatch: pytest.MonkeyPatch):
    set_env(monkeypatch, LLM_TIMEOUT_SECONDS="12.5")
    assert get_llm().default_request_timeout == 12.5


@pytest.mark.parametrize("bad", ["abc", "0", "-3"])
def test_bad_timeout_fails_fast(monkeypatch: pytest.MonkeyPatch, bad: str):
    set_env(monkeypatch, LLM_TIMEOUT_SECONDS=bad)
    with pytest.raises(ValueError, match="LLM_TIMEOUT_SECONDS"):
        get_llm()
