"""Provider factories fail fast when configuration is missing. No network and no provider SDK needed."""

import pytest

from app.core.llminfo import get_embeddings, get_llm

_VARS = (
    "LLM_PROVIDER", "LLM_MODEL", "LLM_API_KEY", "LLM_BASE_URL", "LLM_API_VERSION",
    "EMBED_PROVIDER", "EMBED_MODEL", "EMBED_API_KEY", "EMBED_BASE_URL", "EMBED_API_VERSION",
)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in _VARS:
        monkeypatch.delenv(name, raising=False)


def test_missing_llm_provider_fails_fast() -> None:
    with pytest.raises(ValueError, match="LLM_PROVIDER must be one of"):
        get_llm()


def test_missing_llm_settings_name_the_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    with pytest.raises(ValueError, match="LLM_MODEL"):
        get_llm()


def test_unknown_llm_provider_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "made-up-cloud")
    with pytest.raises(ValueError, match="LLM_PROVIDER must be one of"):
        get_llm()


def test_missing_embedding_provider_fails_fast() -> None:
    with pytest.raises(ValueError, match="EMBED_PROVIDER must be one of"):
        get_embeddings(768)


def test_embedding_settings_are_checked_before_any_import(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMBED_PROVIDER", "azure_openai")
    with pytest.raises(ValueError, match="EMBED_MODEL"):
        get_embeddings(768)
