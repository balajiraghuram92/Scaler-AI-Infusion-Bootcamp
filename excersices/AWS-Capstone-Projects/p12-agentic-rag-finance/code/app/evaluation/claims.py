"""Claim-level faithfulness (the site's definition): a judge splits the answer into claims and marks each one supported or not.
Score = supported claims / all claims. No readable claims means 0.0, so an unreadable judge fails closed."""

from langchain_core.language_models import BaseChatModel

from app.llm.json_io import call_text, parse_json_output
from app.llm.outputs import ClaimList
from app.llm.prompts_agent import claims_prompt


def score_claims(parsed: ClaimList | None) -> float:
    if parsed is None or not parsed.claims:
        return 0.0
    supported = sum(1 for claim in parsed.claims if claim.supported)
    return supported / len(parsed.claims)


def claim_faithfulness(contexts: list[str], answer: str, model: BaseChatModel) -> float:
    raw = call_text(model, claims_prompt(contexts, answer))
    return score_claims(parse_json_output(raw, ClaimList))
