"""Count LLM calls, estimate tokens and time one run. Token numbers are estimates, not provider usage (ADR-003)."""

import time

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage

from app.core.schemas import DeskAnswer, Result

CHARS_PER_TOKEN = 4


def estimate_tokens(text: str) -> int:
    """Ceiling of characters divided by 4. Zero for empty text."""
    return -(-len(text) // CHARS_PER_TOKEN)


def reply_text(content: object) -> str:
    """Some providers return a list of content blocks, not a string. Join the text blocks; never repr() the list."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        return "".join(parts)
    return str(content)


class Meter:
    def __init__(self, model: BaseChatModel, paradigm: str) -> None:
        self._model = model
        self._paradigm = paradigm
        self._started = time.perf_counter()
        self.llm_calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def ask(self, prompt: str) -> str:
        reply = self._model.invoke([HumanMessage(content=prompt)])
        text = reply_text(reply.content)
        self.llm_calls += 1
        self.input_tokens += estimate_tokens(prompt)
        self.output_tokens += estimate_tokens(text)
        return text

    def finish(self, answer: DeskAnswer | None, steps: list[str]) -> Result:
        latency_ms = (time.perf_counter() - self._started) * 1000
        return Result(
            paradigm=self._paradigm,
            answer=answer,
            steps=steps,
            llm_calls=self.llm_calls,
            input_tokens_estimate=self.input_tokens,
            output_tokens_estimate=self.output_tokens,
            latency_ms=round(latency_ms, 3),
        )
