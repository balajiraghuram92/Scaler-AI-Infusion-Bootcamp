"""Pattern 10, hybrid then rerank: take a wide hybrid pool, let the LLM reranker keep the best few, answer from those only."""

from langchain_core.language_models import BaseChatModel

from app.config import ABSTAIN_TOKEN, RERANK_POOL, RERANK_TOP_N
from app.llm.prompts import answer_prompt
from app.patterns.common import Run
from app.retrieval.base import Retriever
from app.retrieval.rerank import rerank
from app.schemas import Result

PATTERN = "10-rerank"


def answer(question: str, retriever: Retriever, model: BaseChatModel) -> Result:
    run = Run(PATTERN, question, retriever, model)
    pool = run.search(question, k=RERANK_POOL)  # recall: wide hybrid pool
    kept, notes = rerank(question, pool, run.ask_json, top_n=RERANK_TOP_N)  # precision: the best few
    for note in notes:
        run.note(note)
    if not kept:
        return run.finish(f"{ABSTAIN_TOKEN}: no candidate passed the reranker.", [])
    return run.finish(run.ask(answer_prompt(question, kept)), kept)
