"""Pre-generation: ask the LLM for one lesson and store it as pending_review.

The batch job, the async job workers, the sync admin route and the on-miss path all call
VariantGenerator.generate, and so do the tests. `llm` is any object with `ainvoke(prompt)`: a plain
chat model in tests, or the LlmGateway (retries, breakers, reroutes) in production.
"""

import asyncio
from typing import Any

from langchain_core.messages import AIMessage
from sqlalchemy.orm import sessionmaker

from app import repository
from app.core.llminfo import enquire_llm
from app.cost_cap import DailyCostCap, Pricing, cost_paise, estimate_tokens
from app.domain import LessonBrief, LessonNotFound
from app.schemas import GeneratedLesson

LEVEL_GUIDE = {
    "beginner": "short sentences, one worked example, no jargon",
    "intermediate": "one worked example and one common mistake; define each term once",
    "advanced": "concise; state assumptions; include one edge case",
}


def build_prompt(brief: LessonBrief, level: str) -> str:
    return (
        "You write one short lesson for a learning app. Reply with JSON only, "
        'shaped as {"body_md": "<markdown lesson>"}.\n'
        f"Lesson title: {brief.title}\n"
        f"Learning objective: {brief.objective}\n"
        f"Audience level: {level} ({LEVEL_GUIDE[level]}).\n"
        "Do not invent statistics, quotes or citations. Keep body_md under 400 words."
    )


def strip_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        text = text.rsplit("```", 1)[0]
    return text.strip()


def parse_generated_lesson(raw: str) -> GeneratedLesson:
    """Raises pydantic.ValidationError, which is a ValueError, on bad JSON or a missing field."""
    return GeneratedLesson.model_validate_json(strip_fences(raw))


def text_of(msg: AIMessage) -> str:
    content = msg.content
    if isinstance(content, str):
        return content
    return "".join(b if isinstance(b, str) else b.get("text", "") for b in content)


def usage_of(msg: AIMessage, prompt: str, text: str) -> tuple[int, int]:
    usage = msg.usage_metadata
    if usage:
        return int(usage["input_tokens"]), int(usage["output_tokens"])
    return estimate_tokens(prompt), estimate_tokens(text)  # fallback when the provider reports no usage


class VariantGenerator:
    def __init__(
        self,
        session_factory: sessionmaker,
        llm: Any,
        cap: DailyCostCap,
        pricing: Pricing,
        model_name: str,
        max_output_tokens: int,
        attempts: int = 1,
    ) -> None:
        """`attempts` is the worst-case number of provider calls for one generation (retries times providers).

        The cap reserves for all of them, so a retry storm cannot overshoot the day's budget.
        """
        if attempts < 1:
            raise ValueError("attempts must be at least 1")
        self.sf = session_factory
        self.llm = llm
        self.cap = cap
        self.pricing = pricing
        self.model_name = model_name
        self.max_output_tokens = max_output_tokens
        self.attempts = attempts

    def estimate_paise(self, prompt: str) -> int:
        """Worst case for one call: prompt estimate in, full output budget out."""
        return cost_paise(estimate_tokens(prompt), self.max_output_tokens, self.pricing)

    async def generate(self, lesson_id: str, level: str, job_id: str | None = None) -> int:
        brief = await asyncio.to_thread(repository.get_lesson_brief, self.sf, lesson_id)
        if brief is None:
            raise LessonNotFound(lesson_id)
        prompt = build_prompt(brief, level)
        single = self.estimate_paise(prompt)
        reservation = await asyncio.to_thread(self.cap.reserve, single * self.attempts)  # may raise
        actual = reservation.paise  # worst case unless the call returns with usage
        try:
            msg = await enquire_llm(self.llm, prompt)
            text = text_of(msg)
            in_tok, out_tok = usage_of(msg, prompt, text)
            failed = int(msg.response_metadata.get("failed_attempts", 0))  # set by the gateway on retries
            actual = cost_paise(in_tok, out_tok, self.pricing) + failed * single
            lesson = parse_generated_lesson(text)  # bad output raises here; nothing is stored
            return await asyncio.to_thread(
                repository.insert_pending_variant,
                self.sf,
                lesson_id,
                level,
                lesson.body_md,
                self.model_name,
                in_tok,
                out_tok,
                actual,
                job_id,
            )
        finally:
            await asyncio.to_thread(self.cap.settle, reservation, actual)
