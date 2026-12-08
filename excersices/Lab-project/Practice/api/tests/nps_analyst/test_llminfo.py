"""Offline tests for LLM config validation, timeout/retry policy, and JSON parsing."""

import pytest

from bots.nps_analyst.core.llminfo import _as_text, get_llm, parse_model
from bots.nps_analyst.schemas import ScoreNarrative

GOOD_ENV = {
    "AZURE_HAIKU_ENDPOINT": "https://example.invalid/anthropic",
    "AZURE_API_KEY": "test-key",
    "AZURE_HAIKU_MODEL_NAME": "test-haiku",
}


def set_env(monkeypatch: pytest.MonkeyPatch, **extra: str) -> None:
    for name, value in GOOD_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)
    for name, value in extra.items():
        monkeypatch.setenv(name, value)


def test_missing_config_fails_fast_and_names_the_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in GOOD_ENV:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="AZURE_HAIKU_ENDPOINT"):
        get_llm()


def test_default_timeout_and_retries_are_set(monkeypatch: pytest.MonkeyPatch) -> None:
    set_env(monkeypatch)
    llm = get_llm()
    assert llm.default_request_timeout == 60.0
    assert llm.max_retries == 2


def test_timeout_can_be_overridden_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    set_env(monkeypatch, LLM_TIMEOUT_SECONDS="12.5")
    assert get_llm().default_request_timeout == 12.5


@pytest.mark.parametrize("bad", ["abc", "0", "-3"])
def test_bad_timeout_fails_fast(monkeypatch: pytest.MonkeyPatch, bad: str) -> None:
    set_env(monkeypatch, LLM_TIMEOUT_SECONDS=bad)
    with pytest.raises(ValueError, match="LLM_TIMEOUT_SECONDS"):
        get_llm()


def test_parse_model_extracts_fenced_json_and_rejects_bad_output() -> None:
    raw = 'Here you go:\n```json\n{"summary": "Overall NPS is +7.5."}\n```'
    parsed = parse_model(raw, ScoreNarrative)
    assert parsed.summary == "Overall NPS is +7.5."

    with pytest.raises(ValueError, match="no JSON object"):
        parse_model("plain prose without braces", ScoreNarrative)

    with pytest.raises(ValueError, match="not valid ScoreNarrative JSON"):
        parse_model('{"wrong_field": 123}', ScoreNarrative)


def test_as_text_skips_thinking_blocks() -> None:
    blocks = [
        {"type": "thinking", "thinking": "internal chain of thought", "signature": "sig"},
        {"type": "text", "text": '{"summary": "Clean text."}'},
    ]
    assert _as_text(blocks) == '{"summary": "Clean text."}'
