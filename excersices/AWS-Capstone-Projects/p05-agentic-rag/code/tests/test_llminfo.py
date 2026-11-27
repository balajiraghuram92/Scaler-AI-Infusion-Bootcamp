"""Model helpers fail fast: missing or unknown config raises ValueError that names variables, not values."""

import pytest
from langchain_anthropic import ChatAnthropic
from langchain_ollama import ChatOllama

from app.core import llminfo

CONFIG_NAMES = [
    "LLM_PROVIDER",
    "OLLAMA_BASE_URL",
    "OLLAMA_MODEL",
    "AZURE_HAIKU_ENDPOINT",
    "AZURE_HAIKU_MODEL_NAME",
    "AZURE_API_KEY",
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_EMBED_DEPLOYMENT",
    "OLLAMA_FAST_MODEL",
    "AZURE_HAIKU_FAST_MODEL_NAME",
]


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for name in CONFIG_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_provider_must_be_chosen_explicitly():
    with pytest.raises(ValueError, match="LLM_PROVIDER"):
        llminfo.get_llm()


def test_unknown_provider_is_rejected(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")

    with pytest.raises(ValueError, match="'ollama' or 'azure'"):
        llminfo.get_llm()


def test_ollama_missing_variables_are_named(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "example-model")

    with pytest.raises(ValueError, match="OLLAMA_BASE_URL"):
        llminfo.get_llm()


def test_ollama_provider_builds_a_local_chat_model(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")
    monkeypatch.setenv("OLLAMA_MODEL", "example-model")

    llm = llminfo.get_llm(max_tokens=100)

    assert isinstance(llm, ChatOllama)
    assert llm.model == "example-model"


def test_azure_provider_needs_the_api_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "azure")
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.test/anthropic")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "example-haiku")

    with pytest.raises(ValueError, match="AZURE_API_KEY"):
        llminfo.get_llm()


def test_azure_provider_builds_a_chat_anthropic_model(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "azure")
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.test/anthropic/v1/messages")
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "example-haiku")
    monkeypatch.setenv("AZURE_API_KEY", "not-a-real-key")

    llm = llminfo.get_llm()

    assert isinstance(llm, ChatAnthropic)


def test_fast_model_needs_its_own_variable_named_in_the_error(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")
    monkeypatch.setenv("OLLAMA_MODEL", "example-main")

    with pytest.raises(ValueError, match="OLLAMA_FAST_MODEL"):
        llminfo.get_fast_llm()


def test_fast_model_is_built_from_its_own_variable(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")
    monkeypatch.setenv("OLLAMA_MODEL", "example-main")
    monkeypatch.setenv("OLLAMA_FAST_MODEL", "example-fast")

    assert llminfo.get_llm().model == "example-main"
    assert llminfo.get_fast_llm().model == "example-fast"


def test_embeddings_need_their_config_and_a_positive_dimension():
    with pytest.raises(ValueError, match="AZURE_OPENAI_ENDPOINT"):
        llminfo.get_embeddings()
    with pytest.raises(ValueError, match="positive"):
        llminfo.get_embeddings(dim=0)
