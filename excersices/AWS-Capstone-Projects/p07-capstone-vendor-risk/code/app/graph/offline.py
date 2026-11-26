"""Offline starter model. NullChatModel replies '{}' to every prompt, so every model-backed finding comes out unknown.

That is the fail-closed answer for "no model configured". It is not a made-up answer: the parsers read '{}' as no verdict.
"""

from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class NullChatModel(BaseChatModel):
    @property
    def _llm_type(self) -> str:
        return "null"

    def _generate(
        self, messages: list[Any], stop: list[str] | None = None, run_manager: Any = None, **kwargs: Any
    ) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content="{}"))])
