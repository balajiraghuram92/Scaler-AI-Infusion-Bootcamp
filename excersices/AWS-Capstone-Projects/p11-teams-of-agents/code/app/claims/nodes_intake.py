"""Agents 1 and 2. Intake classifies the claim (LLM, enum-checked). The extractor reads line items (LLM); Python checks the sum."""

from langchain_core.runnables import RunnableConfig
from typing import Any

from langchain_core.language_models import BaseChatModel

from app.claims.money import parse_amount, sum_amounts
from app.claims.prompts import extract_prompt, intake_prompt
from app.claims.schemas import ClaimInput, ExtractedDoc, IntakeReply
from app.core.llm_json import ask_json


def make_intake(llm: BaseChatModel):
    def intake(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        claim = ClaimInput.model_validate(state["claim"])
        reply = ask_json(llm, intake_prompt(claim.description), IntakeReply)
        return {"category": reply.category}

    return intake


def make_extract(llm: BaseChatModel):
    def extract(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        claim = ClaimInput.model_validate(state["claim"])
        doc = ask_json(llm, extract_prompt(claim.document_text), ExtractedDoc)
        items_total = sum_amounts([line.amount for line in doc.items])
        printed_total = parse_amount(doc.printed_total)
        if items_total != printed_total:
            # Raised on purpose: the guard retries, and a mismatch that persists goes to the human queue.
            raise ValueError(f"line items sum to {items_total} but printed total is {printed_total}")
        return {"doc": doc.model_dump()}

    return extract
