"""Provider-agnostic LLM factory. Fails fast when configuration is missing."""

from langchain_anthropic import ChatAnthropic

from app.core.config import env


def get_llm(max_tokens: int = 400) -> ChatAnthropic:
    """Return a Haiku-class chat model on Azure AI Foundry (Anthropic endpoint)."""
    endpoint = env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    api_key = env("AZURE_API_KEY")
    model_name = env("AZURE_HAIKU_MODEL_NAME")
    if not endpoint or not api_key or not model_name:
        raise ValueError(
            "LLM settings are missing. Set AZURE_HAIKU_ENDPOINT, AZURE_API_KEY and "
            "AZURE_HAIKU_MODEL_NAME in .env (see .env.example)."
        )
    return ChatAnthropic(model=model_name, api_key=api_key, base_url=endpoint, max_tokens=max_tokens)
