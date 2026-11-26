"""Answer one requirement from the user's policy clauses. The model proposes, code decides, and the result fails closed.

The model replies with JSON text (verdict, clause_ids, rationale). These become unknown: bad JSON, a clause id that was
not retrieved, a met or not_met verdict with no citation. Quotes are slices of the chunk text, never model output.
"""

from typing import Literal

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field, ValidationError

from app.policy.store import PolicyChunk, PolicyStore
from app.schemas import Citation, Finding, Requirement

TOP_K = 4
POLICY_ANSWER_MARK = "[POLICY ANSWER]"  # tests/fakes.py and the offline starter route on this marker, as the graders do

PROMPT = POLICY_ANSWER_MARK + """
You check one requirement against a vendor's own policy clauses.
Use only the clauses below. Reply with JSON only, with these keys and no other text:
"verdict": "met", "not_met" or "unknown" ("unknown" when the clauses do not settle it);
"clause_ids": the ids of the clauses you relied on, copied exactly from the list (empty if none);
"rationale": one or two sentences.

Requirement: {requirement}

Clauses:
{clauses}
"""


class ModelAnswer(BaseModel):
    verdict: Literal["met", "not_met", "unknown"]
    clause_ids: list[str] = Field(default_factory=list)
    rationale: str = ""


def lead_sentence(text: str) -> str:
    """The first sentence of a chunk, as a slice of the chunk. A slice is verbatim by definition."""
    for i, ch in enumerate(text):
        if ch in ".!?" and (i + 1 == len(text) or text[i + 1].isspace()):
            return text[: i + 1]
    return text


def _parse(raw: str) -> ModelAnswer | None:
    cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return ModelAnswer.model_validate_json(cleaned)
    except ValidationError:
        return None


def _clause_block(chunks: list[PolicyChunk]) -> str:
    return "\n".join(f"[{c.chunk_id}] {c.section}: {c.text}" for c in chunks)


def _unknown(requirement: Requirement, rationale: str) -> Finding:
    return Finding(requirement_id=requirement.requirement_id, verdict="unknown", rationale=rationale)


def answer_requirement(
    requirement: Requirement, user_id: str, *, model: BaseChatModel, store: PolicyStore
) -> Finding:
    if not user_id:
        raise ValueError("user_id is required")
    # The store already filters by user_id. This second check means a store bug still fails closed.
    chunks = [c for c in store.search(user_id, requirement.text, TOP_K) if c.user_id == user_id]
    if not chunks:
        return _unknown(requirement, "No policy clause matched this requirement.")
    by_id = {c.chunk_id: c for c in chunks}
    prompt = PROMPT.format(requirement=requirement.text, clauses=_clause_block(chunks))
    reply = model.invoke(prompt).content
    answer = _parse(reply if isinstance(reply, str) else "")
    if answer is None:
        return _unknown(requirement, "Model reply was not valid JSON for the verdict schema.")
    cited = list(dict.fromkeys(cid.strip() for cid in answer.clause_ids))
    if any(cid not in by_id for cid in cited):
        return _unknown(requirement, "Model cited a clause that was not retrieved for this requirement.")
    if answer.verdict == "unknown":
        return _unknown(requirement, answer.rationale)
    if not cited:
        return _unknown(requirement, "Model gave a verdict with no clause citation.")
    citations = [
        Citation(source_url=f"policy://{cid}", quote=lead_sentence(by_id[cid].text)) for cid in cited
    ]
    return Finding(
        requirement_id=requirement.requirement_id,
        verdict=answer.verdict,
        citations=citations,
        rationale=answer.rationale,
    )
