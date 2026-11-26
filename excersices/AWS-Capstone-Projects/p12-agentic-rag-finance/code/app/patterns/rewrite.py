"""Pattern 3, query rewriting: turn a chat question into policy-style queries, search each one, merge the hits."""

from langchain_core.language_models import BaseChatModel

from app.config import MAX_QUERIES, RETRIEVAL_K
from app.llm.outputs import QueryList
from app.llm.prompts import answer_prompt, rewrite_prompt
from app.patterns.common import Run, dedupe, usable_queries
from app.retrieval.base import Retriever
from app.schemas import Chunk, Result

PATTERN = "3-rewrite"


def answer(question: str, retriever: Retriever, model: BaseChatModel) -> Result:
    run = Run(PATTERN, question, retriever, model)
    plan = run.ask_json(rewrite_prompt(question, MAX_QUERIES), QueryList)
    queries = usable_queries(plan.queries if plan else [], MAX_QUERIES)
    if not queries:
        run.note("rewrite gave no usable queries, using the question")
        queries = [question]
    pooled: list[Chunk] = []
    for query in queries:  # at most MAX_QUERIES searches
        pooled.extend(run.search(query))
    chunks = dedupe(pooled)[: 2 * RETRIEVAL_K]  # cap the merged context
    text = run.ask(answer_prompt(question, chunks))
    return run.finish(text, chunks)
