"""LLM judge for rationale quality. Output is JSON text parsed into JudgeVerdict. Unparseable output returns None, which counts as not passing."""
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.core.structured import parse_json_model
from app.kyc.rationale import message_text

JUDGE_PROMPT = (
    "You grade a KYC rationale. Check three things: it is clear, every claim is supported by the facts given, "
    "and it invents nothing. Reply with JSON only: "
    '{"score": 1-5, "passes": true or false, "reason": "..."}.'
)


class JudgeVerdict(BaseModel):
    score: int = Field(ge=1, le=5)
    passes: bool
    reason: str = Field(min_length=1, max_length=300)


def judge_rationale(llm: BaseChatModel, rationale: str, facts: str) -> JudgeVerdict | None:
    messages = [
        SystemMessage(content=JUDGE_PROMPT),
        HumanMessage(content=f"Facts:\n{facts}\n\nRationale:\n{rationale}"),
    ]
    return parse_json_model(message_text(llm.invoke(messages).content), JudgeVerdict)
