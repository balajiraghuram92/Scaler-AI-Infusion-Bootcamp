"""Prompt builders. Each prompt opens with a [[TASK: name]] tag: a visible label in the trace, and the key the offline test model reads."""

import re

from app.config import ABSTAIN_TOKEN
from app.schemas import Chunk

TASK_TAG = "[[TASK: {name}]]"
TASK_PATTERN = re.compile(r"\[\[TASK: (\w+)\]\]")


def tagged(name: str, body: str) -> str:
    return f"{TASK_TAG.format(name=name)}\n{body}"


def format_context(chunks: list[Chunk]) -> str:
    if not chunks:
        return "(no context)"
    lines = []
    for c in chunks:
        label = "EXTERNAL, UNVERIFIED WEB" if c.domain == "web" else c.title
        lines.append(f"[{c.chunk_id}] ({label}) {c.text}")
    return "\n".join(lines)


def answer_prompt(question: str, chunks: list[Chunk], notes: list[str] | None = None) -> str:
    notes_text = "\n".join(f"- {n}" for n in notes) if notes else "(none)"
    body = (
        "Answer the question using only the context. Cite each claim with its chunk id in square brackets, "
        "for example [doc-id#1]. Say when a claim comes from unverified web text.\n"
        f"If the context does not support an answer, reply exactly {ABSTAIN_TOKEN}.\n\n"
        f"Notes from sub-questions:\n{notes_text}\n\n"
        f"Question: {question}\n\nContext:\n{format_context(chunks)}"
    )
    return tagged("answer", body)


def route_prompt(question: str, domains: list[str]) -> str:
    body = (
        "Choose the policy domains needed to answer the question. Use only names from this list: "
        f"{', '.join(domains)}.\n"
        'Return JSON only: {"domains": ["..."], "reason": "..."}\n\n'
        f"Question: {question}"
    )
    return tagged("route", body)


def rewrite_prompt(question: str, max_queries: int) -> str:
    body = (
        f"Rewrite the question as at most {max_queries} short search queries in policy wording, "
        'for example "trade surveillance alert deadline". '
        'Return JSON only: {"queries": ["..."]}\n\n'
        f"Question: {question}"
    )
    return tagged("rewrite", body)


def decompose_prompt(question: str, max_hops: int) -> str:
    body = (
        f"Split the question into at most {max_hops} sub-questions, each answerable from one policy. "
        'Return JSON only: {"queries": ["..."]}\n\n'
        f"Question: {question}"
    )
    return tagged("decompose", body)


def hyde_prompt(question: str) -> str:
    body = (
        "Write a short hypothetical policy passage that would answer the question, in policy wording. "
        "It is only a search aid: do not cite anything. Plain text only.\n\n"
        f"Question: {question}"
    )
    return tagged("hyde", body)


def grade_chunk_prompt(question: str, chunk: Chunk) -> str:
    body = (
        "Does this chunk help answer the question? "
        'Return JSON only: {"relevant": true or false}\n\n'
        f"Question: {question}\n\nChunk [{chunk.chunk_id}]: {chunk.text}"
    )
    return tagged("grade_chunk", body)


def grade_evidence_prompt(question: str, chunks: list[Chunk]) -> str:
    body = (
        "Is this context enough to answer every part of the question? "
        'Return JSON only: {"sufficient": true or false, "reason": "..."}\n\n'
        f"Question: {question}\n\nContext:\n{format_context(chunks)}"
    )
    return tagged("grade_evidence", body)


def retry_query_prompt(question: str, previous_query: str, reason: str) -> str:
    body = (
        f"The last search did not find enough evidence. Grader reason: {reason}\n"
        f"Previous query: {previous_query}\n"
        "Write one better search query in policy wording. Plain text only.\n\n"
        f"Question: {question}"
    )
    return tagged("retry_query", body)


def plan_prompt(question: str, max_steps: int) -> str:
    body = (
        f"Plan at most {max_steps} search steps that together cover every part of the question. "
        'Return JSON only: {"queries": ["..."]}\n\n'
        f"Question: {question}"
    )
    return tagged("plan", body)


def check_prompt(question: str, draft: str, chunks: list[Chunk]) -> str:
    body = (
        "Check that every claim in the draft is supported by the context and that every part of the "
        'question is answered. Return JSON only: {"approved": true or false, "issues": "..."}\n\n'
        f"Question: {question}\n\nDraft:\n{draft}\n\nContext:\n{format_context(chunks)}"
    )
    return tagged("check", body)


def revise_prompt(question: str, draft: str, issues: str, chunks: list[Chunk]) -> str:
    body = (
        f"Rewrite the draft to fix these issues: {issues}\n"
        "Use only the context, keep the citations, and reply with the revised answer only.\n\n"
        f"Question: {question}\n\nDraft:\n{draft}\n\nContext:\n{format_context(chunks)}"
    )
    return tagged("revise", body)


def judge_prompt(tag: str, criterion: str, question: str, contexts: list[str], answer: str) -> str:
    context_text = "\n---\n".join(contexts) if contexts else "(no context)"
    body = (
        f"{criterion} Score from 0.0 (fails) to 1.0 (fully meets it). "
        'Return JSON only: {"score": <number>, "reason": "<short reason>"}\n\n'
        f"Question: {question}\n\nContext:\n{context_text}\n\nAnswer:\n{answer}"
    )
    return tagged(tag, body)
