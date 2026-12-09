"""Offline scripted LLM for investment_committee tests (routes by ROLE:<name> marker)."""

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field


class RoutedCommitteeFakeChat(BaseChatModel):
    rules: list[tuple[str, str]] = Field(default_factory=list)
    calls: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "routed-committee-fake"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = "\n".join(str(m.content) for m in messages)
        for marker, reply in self.rules:
            if marker in prompt:
                self.calls.append(marker)
                return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])
        raise AssertionError(f"RoutedCommitteeFakeChat: no rule matched prompt: {prompt[:160]}")


def standard_committee_rules(
    *,
    chair_decision: str = "BUY",
    chair_confidence: int = 82,
    judge_verdict: str = "BUY",
) -> list[tuple[str, str]]:
    return [
        ("ROLE:bull_analyst", '{"points": [{"text": "Strong revenue growth", "fact_ids": ["F-01"]}]}'),
        ("ROLE:bear_analyst", '{"points": [{"text": "Execution risk remains", "fact_ids": ["F-02"]}]}'),
        (
            "ROLE:portfolio_chair",
            f'{{"decision": "{chair_decision}", "confidence": {chair_confidence}, '
            '"rationale": "Backed by F-01 and F-02.", "cited_fact_ids": ["F-01", "F-02"]}',
        ),
        ("ROLE:devil_advocate", '{"weakest_claim": "Growth could slow", "fact_ids": ["F-02"]}'),
        (
            "ROLE:committee_judge",
            f'{{"verdict": "{judge_verdict}", "rationale": "Thesis holds.", "cited_fact_ids": ["F-01"]}}',
        ),
    ]
