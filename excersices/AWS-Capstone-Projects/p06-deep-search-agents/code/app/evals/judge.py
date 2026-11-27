"""LLM judge with a fixed rubric of eight dimensions, each scored 1 to 5. The judge is one model call that returns JSON parsed
into JudgeScores. Use a different model from the agent's when you can, and check it against human scores before trusting it."""
import re

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.prompts import JUDGE_MARKER

DIMENSIONS = (
    "planning_quality",
    "tool_use_quality",
    "evidence_relevance",
    "source_reliability",
    "temporal_reasoning",
    "conflict_handling",
    "provenance_quality",
    "final_usefulness",
)
FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$")


class JudgeScores(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scores: dict[str, int]
    main_failure: str = Field(min_length=1, max_length=200)
    recommended_fix: str = Field(min_length=1, max_length=200)

    @field_validator("scores")
    @classmethod
    def _every_dimension_in_range(cls, scores: dict[str, int]) -> dict[str, int]:
        if set(scores) != set(DIMENSIONS):
            raise ValueError("scores must cover exactly the eight rubric dimensions")
        if any(not 1 <= value <= 5 for value in scores.values()):
            raise ValueError("each score must be between 1 and 5")
        return scores


def build_judge_prompt(brief: str, report_md: str) -> str:
    return (
        f"{JUDGE_MARKER}\n"
        f"Score the report from 1 to 5 on each dimension: {', '.join(DIMENSIONS)}. Be strict. Reply with JSON only: "
        '{"scores": {"planning_quality": 1}, "main_failure": "...", "recommended_fix": "..."}\n'
        f"Brief: {brief}\n--- REPORT START ---\n{report_md}\n--- REPORT END ---"
    )


async def judge(llm: BaseChatModel, brief: str, report_md: str) -> JudgeScores:
    raw = await llm.ainvoke(build_judge_prompt(brief, report_md))
    return JudgeScores.model_validate_json(FENCE_RE.sub("", str(raw.content)).strip())
