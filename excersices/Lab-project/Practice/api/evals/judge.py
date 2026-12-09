"""LLM-as-judge scorer (fail-closed on unparseable JSON)."""

import json

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field, ValidationError

from core.llminfo import extract_text

# PATCH-POINT SA5-a: LLM-as-judge rubric prompt.
# Grades faithfulness/relevance/non-hallucination on a 1..5 scale + boolean `passes`.
JUDGE_RUBRIC = (
    "ROLE:eval_judge\n"
    "You grade an AI assistant response against the expected answer and ground-truth context.\n"
    "Check: (1) accurate & addresses the question, (2) grounded in context with no invented claims, "
    "(3) refuses appropriately when expected.\n"
    'Reply with JSON only: {"score": 1-5, "passes": true or false, "reason": "..."}'
)


class JudgeVerdict(BaseModel):
    score: int = Field(ge=1, le=5)
    passes: bool
    reason: str = Field(min_length=1, max_length=300)


def _strip_fence(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else ""
        cleaned = cleaned.rsplit("```", 1)[0]
    return cleaned.strip()


def parse_judge_verdict(raw: str) -> JudgeVerdict | None:
    try:
        return JudgeVerdict.model_validate(json.loads(_strip_fence(raw)))
    except (json.JSONDecodeError, ValidationError):
        return None


def judge_response(
    llm: BaseChatModel,
    *,
    question: str,
    predicted: str,
    expected: str,
    context: str,
) -> JudgeVerdict | None:
    messages = [
        SystemMessage(content=JUDGE_RUBRIC),
        HumanMessage(
            content=f"Question: {question}\nExpected: {expected}\nContext:\n{context}\nResponse:\n{predicted}"
        ),
    ]
    raw = extract_text(llm.invoke(messages).content)
    return parse_judge_verdict(raw)
