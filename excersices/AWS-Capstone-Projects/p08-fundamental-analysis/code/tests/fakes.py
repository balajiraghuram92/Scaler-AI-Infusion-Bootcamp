"""Offline scripted chat model. Each call is routed by the ROLE line in its system prompt (see app/prompts.py)."""

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

ROLE_PREFIX = "ROLE: "  # the same contract as app/prompts.py


class ScriptedFakeChatModel(BaseChatModel):
    """Returns the scripted reply for the role. Records every call and the last user prompt per role."""

    script: dict[str, str]  # role -> reply text (valid JSON, or junk to test parsing)
    raise_for: set[str] = Field(default_factory=set)  # roles that simulate a provider failure
    calls: list[str] = Field(default_factory=list)
    prompts: dict[str, str] = Field(default_factory=dict)

    @property
    def _llm_type(self) -> str:
        return "scripted-fake"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        role = str(messages[0].content).split(ROLE_PREFIX, 1)[1].split("\n", 1)[0].strip()
        self.calls.append(role)
        self.prompts[role] = str(messages[-1].content)
        if role in self.raise_for:
            raise RuntimeError(f"scripted provider failure for {role}")
        reply = self.script.get(role, "{}")
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])
