"""Pattern 2, routing: the model picks policy domains first, then search runs only inside them."""

from langchain_core.language_models import BaseChatModel

from app.llm.outputs import RouteDecision
from app.llm.prompts import answer_prompt, route_prompt
from app.patterns.common import Run
from app.retrieval.base import Retriever
from app.schemas import Result

PATTERN = "2-routing"


def answer(question: str, retriever: Retriever, model: BaseChatModel) -> Result:
    run = Run(PATTERN, question, retriever, model)
    known = retriever.domains()
    decision = run.ask_json(route_prompt(question, known), RouteDecision)
    # Keep only names that exist in the corpus. Nothing the model invents reaches the store filter.
    chosen = {d for d in (decision.domains if decision else []) if d in known}
    if chosen:
        run.note(f"route: {sorted(chosen)}")
    else:
        run.note("route: no valid domain from the model, searching every domain")
    chunks = run.search(question, domains=chosen or None)
    text = run.ask(answer_prompt(question, chunks))
    return run.finish(text, chunks)
