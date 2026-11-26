"""Pattern 8, planner and checker: a planner splits the work, a researcher searches, a writer drafts,
and a checker approves the draft or sends it back once. If the checker still refuses, the pattern abstains."""

from langchain_core.language_models import BaseChatModel

from app.config import ABSTAIN_TOKEN, MAX_QUERIES, MAX_REVISIONS
from app.llm.outputs import Check, QueryList
from app.llm.prompts import answer_prompt, check_prompt, plan_prompt, revise_prompt
from app.patterns.common import Run, dedupe, is_abstention, usable_queries
from app.retrieval.base import Retriever
from app.schemas import Chunk, Result

PATTERN = "8-planner-checker"


def answer(question: str, retriever: Retriever, model: BaseChatModel) -> Result:
    run = Run(PATTERN, question, retriever, model)
    plan = run.ask_json(plan_prompt(question, MAX_QUERIES), QueryList)  # planner
    steps = usable_queries(plan.queries if plan else [], MAX_QUERIES)
    if not steps:
        run.note("planner gave no usable steps, using the question")
        steps = [question]
    pooled: list[Chunk] = []
    for step in steps:  # researcher: at most MAX_QUERIES searches
        pooled.extend(run.search(step))
    chunks = dedupe(pooled)
    draft = run.ask(answer_prompt(question, chunks))  # writer
    if is_abstention(draft):
        return run.finish(draft, chunks)
    for revision in range(MAX_REVISIONS + 1):  # checker, then at most MAX_REVISIONS rewrites
        check = run.ask_json(check_prompt(question, draft, chunks), Check)
        approved = check is not None and check.approved
        run.note(f"check {revision}: approved={approved}")
        if approved:
            return run.finish(draft, chunks)
        if revision == MAX_REVISIONS:
            break
        issues = check.issues if check is not None else "checker output was not valid JSON"
        draft = run.ask(revise_prompt(question, draft, issues, chunks))
    return run.finish(f"{ABSTAIN_TOKEN}: the checker did not approve a grounded answer.", chunks)
