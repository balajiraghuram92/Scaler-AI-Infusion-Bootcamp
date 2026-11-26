"""Pattern 5, self-reflective retry: a grader judges the evidence; a failed grade rewrites the query and retries, up to max_attempts."""

from langchain_core.language_models import BaseChatModel

from app.config import ABSTAIN_TOKEN, MAX_ATTEMPTS
from app.llm.outputs import EvidenceGrade
from app.llm.prompts import answer_prompt, grade_evidence_prompt, retry_query_prompt
from app.patterns.common import Run
from app.retrieval.base import Retriever
from app.schemas import Chunk, Result

PATTERN = "5-self-reflective"


def answer(
    question: str, retriever: Retriever, model: BaseChatModel, max_attempts: int = MAX_ATTEMPTS
) -> Result:
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    run = Run(PATTERN, question, retriever, model)
    query = question
    chunks: list[Chunk] = []
    sufficient = False
    for attempt in range(1, max_attempts + 1):  # the explicit loop limit
        chunks = run.search(query)
        grade = run.ask_json(grade_evidence_prompt(question, chunks), EvidenceGrade)
        sufficient = grade is not None and grade.sufficient
        run.note(f"attempt {attempt}: sufficient={sufficient}")
        if sufficient or attempt == max_attempts:
            break
        reason = grade.reason if grade is not None else "grader output was not valid JSON"
        query = run.ask(retry_query_prompt(question, query, reason)).strip() or question
    if not sufficient:
        run.note(f"stopped after {max_attempts} attempts without sufficient evidence")
        text = f"{ABSTAIN_TOKEN}: the policies did not support an answer within {max_attempts} attempts."
        return run.finish(text, chunks)
    return run.finish(run.ask(answer_prompt(question, chunks)), chunks)
