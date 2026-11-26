"""Pattern 1, naive RAG: search the raw question once, answer once. The baseline the other seven must beat."""

from langchain_core.language_models import BaseChatModel

from app.llm.prompts import answer_prompt
from app.patterns.common import Run
from app.retrieval.base import Retriever
from app.schemas import Result

PATTERN = "1-naive"


def answer(question: str, retriever: Retriever, model: BaseChatModel) -> Result:
    run = Run(PATTERN, question, retriever, model)
    chunks = run.search(question)
    text = run.ask(answer_prompt(question, chunks))
    return run.finish(text, chunks)
