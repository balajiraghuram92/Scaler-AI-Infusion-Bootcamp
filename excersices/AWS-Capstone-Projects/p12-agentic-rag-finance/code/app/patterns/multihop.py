"""Pattern 4, multi-hop decomposition: split the question, answer each hop from its own search, then synthesise."""

from langchain_core.language_models import BaseChatModel

from app.config import MAX_HOPS
from app.llm.outputs import QueryList
from app.llm.prompts import answer_prompt, decompose_prompt
from app.patterns.common import Run, dedupe, usable_queries
from app.retrieval.base import Retriever
from app.schemas import Chunk, Result

PATTERN = "4-multihop"
HOP_K = 2  # chunks per hop; the final answer sees the union of all hops


def answer(question: str, retriever: Retriever, model: BaseChatModel) -> Result:
    run = Run(PATTERN, question, retriever, model)
    plan = run.ask_json(decompose_prompt(question, MAX_HOPS), QueryList)
    hops = usable_queries(plan.queries if plan else [], MAX_HOPS)
    if not hops:
        run.note("decomposition gave no usable sub-questions, using the question")
        hops = [question]
    notes: list[str] = []
    pooled: list[Chunk] = []
    for hop in hops:  # at most MAX_HOPS searches and sub-answers
        chunks = run.search(hop, k=HOP_K)
        pooled.extend(chunks)
        notes.append(f"{hop} -> {run.ask(answer_prompt(hop, chunks))}")
    chunks = dedupe(pooled)
    text = run.ask(answer_prompt(question, chunks, notes))
    return run.finish(text, chunks)
