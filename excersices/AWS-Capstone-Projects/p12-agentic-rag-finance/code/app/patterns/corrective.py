"""Pattern 6, corrective RAG: grade each chunk; if too few are relevant, fall back to web search and label the web text."""

import httpx
from langchain_core.language_models import BaseChatModel

from app.config import ABSTAIN_TOKEN, MIN_RELEVANT, WEB_K
from app.llm.outputs import ChunkGrade
from app.llm.prompts import answer_prompt, grade_chunk_prompt
from app.patterns.common import Run
from app.retrieval.base import Retriever
from app.schemas import Chunk, Result
from app.web.search import WebSearch

PATTERN = "6-corrective"


def answer(
    question: str, retriever: Retriever, model: BaseChatModel, *, web: WebSearch | None = None
) -> Result:
    run = Run(PATTERN, question, retriever, model)
    chunks = run.search(question)
    relevant: list[Chunk] = []
    for chunk in chunks:  # one grade per retrieved chunk, bounded by RETRIEVAL_K
        verdict = run.ask_json(grade_chunk_prompt(question, chunk), ChunkGrade)
        if verdict is not None and verdict.relevant:
            relevant.append(chunk)
    run.note(f"relevant chunks: {len(relevant)} of {len(chunks)}")
    context = relevant
    if len(relevant) < MIN_RELEVANT:  # the web is consulted only when retrieval is weak
        context = relevant + _web_fallback(run, question, web)
    if not context:
        return run.finish(f"{ABSTAIN_TOKEN}: no policy or web evidence was found.", [])
    return run.finish(run.ask(answer_prompt(question, context)), context)


def _web_fallback(run: Run, question: str, web: WebSearch | None) -> list[Chunk]:
    if web is None:
        run.note("weak retrieval and no web tool given; not answering from weak evidence")
        return []
    run.web_calls += 1
    try:
        hits = web.search(question, k=WEB_K)
    except (httpx.HTTPError, ValueError) as exc:  # outage, or a reply the parser cannot read
        run.note(f"web fallback failed ({type(exc).__name__}); abstaining if nothing else is left")
        return []
    run.note(f"weak retrieval: web fallback added {[c.chunk_id for c in hits]}")
    return hits
