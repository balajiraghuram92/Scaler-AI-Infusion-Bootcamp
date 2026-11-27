"""Prompt builders for the reranker (pattern 10), the tool-using agent (pattern 9) and claim-level faithfulness."""

from app.llm.prompts import format_context, tagged
from app.schemas import Chunk


def rerank_prompt(question: str, chunks: list[Chunk]) -> str:
    body = (
        "Score how well each chunk answers the question, from 1 (irrelevant) to 10 (answers it). "
        "Score every chunk id listed, and do not add ids that are not listed. "
        'Return JSON only: {"scores": [{"chunk_id": "...", "relevance": 1-10}]}\n\n'
        f"Question: {question}\n\nChunks:\n{format_context(chunks)}"
    )
    return tagged("rerank", body)


def agent_step_prompt(question: str, domains: list[str], chunks: list[Chunk], steps_left: int) -> str:
    body = (
        "You are a buy-side compliance analyst. Choose the next action for this question. "
        f"Actions: search (one domain from [{', '.join(domains)}] and one query), "
        "calculate (quick_ratio or current_ratio from figures already found), "
        "or answer (only when every part of the question has a source). "
        "Never estimate a figure. If a figure is missing, search for it. "
        f"You have {steps_left} steps left. "
        'Return JSON only, for example {"action": "search", "domain": "...", "query": "..."} '
        'or {"action": "calculate", "name": "quick_ratio", "current_assets": 498.0, '
        '"inventories": 119.8, "current_liabilities": 307.4} or {"action": "answer"}.\n\n'
        f"Question: {question}\n\nEvidence so far:\n{format_context(chunks)}"
    )
    return tagged("agent_step", body)


def claims_prompt(contexts: list[str], answer: str) -> str:
    context_text = "\n---\n".join(contexts) if contexts else "(no context)"
    body = (
        "Split the answer into separate factual claims. For each claim, say whether the context supports it. "
        'Return JSON only: {"claims": [{"text": "...", "supported": true or false}]}\n\n'
        f"Context:\n{context_text}\n\nAnswer:\n{answer}"
    )
    return tagged("claims", body)
