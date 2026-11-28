"""LLM helpers. Names are provider-agnostic; the Azure OpenAI chat model sits behind them.

Every LLM call goes through LangChain classes. Missing config raises ValueError (no fallback replies).
The planner and the writer read different deployment variables, so a stronger model can plan (cost-aware split).
"""

from __future__ import annotations

import os
from typing import TypeVar

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_openai import AzureChatOpenAI
from pydantic import BaseModel

ModelT = TypeVar("ModelT", bound=BaseModel)


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(
    max_tokens: int = 500,
    timeout: float = 60.0,
    deployment_var: str = "AZURE_OPENAI_CHAT_DEPLOYMENT",
) -> AzureChatOpenAI:
    endpoint = _env("AZURE_OPENAI_ENDPOINT").rstrip("/")
    api_key = _env("AZURE_API_KEY")
    deployment = _env(deployment_var)
    api_version = _env("AZURE_OPENAI_API_VERSION") or "2024-10-21"
    if not endpoint or not api_key or not deployment:
        raise ValueError(
            "Azure chat settings are missing: set AZURE_OPENAI_ENDPOINT, AZURE_API_KEY "
            f"and {deployment_var} in .env."
        )
    return AzureChatOpenAI(
        azure_endpoint=endpoint,
        api_key=api_key,
        azure_deployment=deployment,
        api_version=api_version,
        max_tokens=max_tokens,
        timeout=timeout,
        max_retries=2,
        temperature=0.2,
    )


def parse_json_model(text: str, model_cls: type[ModelT]) -> ModelT:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").removeprefix("json").strip()
    try:
        return model_cls.model_validate_json(cleaned)
    except ValueError as exc:  # pydantic's ValidationError subclasses ValueError
        raise ValueError(f"LLM reply is not valid {model_cls.__name__} JSON: {exc}") from exc


async def ainvoke_json(llm: BaseChatModel, prompt: str, model_cls: type[ModelT]) -> ModelT:
    reply = await llm.ainvoke([HumanMessage(content=prompt)])
    return parse_json_model(str(reply.content), model_cls)
