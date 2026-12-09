"""Offline fake LLM supporting with_structured_output(IntentDecision) and sub-bot prompts."""

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda
from pydantic import Field

from bots.assistant.schemas import IntentDecision


class ScriptedAssistantLLM(BaseChatModel):
    """Routes supervisor structured classification AND specialist role prompts offline."""

    route_rules: list[tuple[str, IntentDecision]] = Field(default_factory=list)
    default_decision: IntentDecision = Field(
        default_factory=lambda: IntentDecision(bot_id="clarify", confidence=0.40, reason="ambiguous")
    )
    chat_rules: list[tuple[str, str]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted-assistant-fake"

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Any:
        def _classify(prompt_input: Any) -> Any:
            text = str(prompt_input)
            user_msg = text.rsplit("Message:", 1)[-1]
            for keyword, decision in self.route_rules:
                if keyword.lower() in user_msg.lower():
                    return decision if isinstance(decision, schema) else schema.model_validate(decision.model_dump())
            return self.default_decision

        return RunnableLambda(_classify)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = "\n".join(str(m.content) for m in messages)
        for marker, reply in self.chat_rules:
            if marker in prompt:
                return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])
        raise AssertionError(f"ScriptedAssistantLLM: no chat rule matched: {prompt[:160]}")
