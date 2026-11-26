"""Pattern 7, HyDE: the model writes a hypothetical policy passage and that passage is the search query.
The answer is still written from real retrieved chunks, never from the passage."""

from langchain_core.language_models import BaseChatModel

from app.llm.prompts import answer_prompt, hyde_prompt
from app.patterns.common import Run
from app.retrieval.base import Retriever
from app.schemas import Result

PATTERN = "7-hyde"


def answer(question: str, retriever: Retriever, model: BaseChatModel) -> Result:
    run = Run(PATTERN, question, retriever, model)
    passage = run.ask(hyde_prompt(question)).strip()
    if not passage:
        run.note("empty hypothetical passage, searching with the question instead")
        passage = question
    run.note(f"hypothetical passage: {passage[:120]!r}")
    chunks = run.search(passage)
    text = run.ask(answer_prompt(question, chunks))
    return run.finish(text, chunks)
