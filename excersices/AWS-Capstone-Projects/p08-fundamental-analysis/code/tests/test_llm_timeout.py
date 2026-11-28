"""Per-call LLM timeout: env parsing, the value reaching the client, and fail-fast errors. Offline, no keys, no network.

load_dotenv is replaced with a no-op so these tests never read a .env file.
"""

import pytest

from app.core import llminfo

GOOD_ENV = {
    "AZURE_HAIKU_ENDPOINT": "https://example.invalid/anthropic",
    "AZURE_API_KEY": "test-key-not-real",
    "AZURE_HAIKU_MODEL_NAME": "test-model",
}


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch):
    monkeypatch.setattr(llminfo, "load_dotenv", lambda *a, **k: False)
    monkeypatch.delenv("LLM_TIMEOUT_S", raising=False)
    for name, value in GOOD_ENV.items():
        monkeypatch.setenv(name, value)


def test_unset_timeout_uses_the_default_of_60_seconds():
    assert llminfo.llm_timeout_seconds() == 60.0


def test_blank_timeout_uses_the_default(monkeypatch):
    monkeypatch.setenv("LLM_TIMEOUT_S", "   ")
    assert llminfo.llm_timeout_seconds() == 60.0


@pytest.mark.parametrize("raw, expected", [("45", 45.0), (" 12.5 ", 12.5), ("0.5", 0.5)])
def test_valid_values_parse(monkeypatch, raw, expected):
    monkeypatch.setenv("LLM_TIMEOUT_S", raw)
    assert llminfo.llm_timeout_seconds() == expected


@pytest.mark.parametrize("raw", ["abc", "10s", "0", "-3", "nan", "inf"])
def test_bad_values_fail_fast(monkeypatch, raw):
    monkeypatch.setenv("LLM_TIMEOUT_S", raw)
    with pytest.raises(ValueError, match="LLM_TIMEOUT_S"):
        llminfo.llm_timeout_seconds()


def test_get_llm_passes_the_timeout_to_the_client(monkeypatch):
    seen = {}

    class FakeChatAnthropic:
        def __init__(self, **kwargs):
            seen.update(kwargs)

    monkeypatch.setattr(llminfo, "ChatAnthropic", FakeChatAnthropic)
    monkeypatch.setenv("LLM_TIMEOUT_S", "45")
    llminfo.get_llm(max_tokens=300)
    assert seen["timeout"] == 45.0
    assert seen["max_tokens"] == 300
    assert seen["model"] == "test-model"


def test_get_llm_default_timeout_reaches_the_real_client():
    llm = llminfo.get_llm()
    assert llm.default_request_timeout == 60.0


def test_get_llm_real_client_takes_the_env_value(monkeypatch):
    monkeypatch.setenv("LLM_TIMEOUT_S", "7")
    assert llminfo.get_llm().default_request_timeout == 7.0


def test_bad_timeout_stops_get_llm_before_any_client_is_built(monkeypatch):
    built = []
    monkeypatch.setattr(llminfo, "ChatAnthropic", lambda **kw: built.append(kw))
    monkeypatch.setenv("LLM_TIMEOUT_S", "-1")
    with pytest.raises(ValueError, match="positive"):
        llminfo.get_llm()
    assert built == []


def test_missing_credentials_still_fail_before_the_timeout_is_read(monkeypatch):
    monkeypatch.delenv("AZURE_API_KEY")
    monkeypatch.setenv("LLM_TIMEOUT_S", "not-a-number")
    with pytest.raises(ValueError, match="API key"):
        llminfo.get_llm()
