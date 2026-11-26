"""Prompt, text extraction and parsing for the rationale call. Data minimisation: findings only, no identity fields."""
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from app.core.structured import parse_json_model
from app.kyc.schemas import RationaleOut, RuleFinding

SYSTEM_PROMPT = (
    "You write a short KYC rationale for a human reviewer. "
    "Use only the rule findings you are given. Do not invent facts. "
    'Reply with JSON only: {"rationale": "...", "suggested_decision": "approve" | "refer" | "reject"}.'
)


def build_messages(findings: list[RuleFinding]) -> list[BaseMessage]:
    lines = [f"- {f.rule_id}: {f.status} ({f.evidence})" for f in findings]
    body = "Rule findings for one applicant:\n" + "\n".join(lines)
    return [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=body)]


def message_text(content: str | list) -> str:
    """Providers may return a string or a list of content blocks."""
    if isinstance(content, str):
        return content
    return "".join(block.get("text", "") for block in content if isinstance(block, dict))


def parse_rationale(text: str) -> RationaleOut | None:
    return parse_json_model(text, RationaleOut)
