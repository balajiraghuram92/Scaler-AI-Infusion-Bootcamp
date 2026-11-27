"""Plain RAG baseline (site step 1): search the store, one model call, no router, no grading, no web.

It uses the same store, the same ask() and the same fence as the agent, so Phase 8 compares like with like.
"""

from langchain_core.language_models import BaseChatModel

from app.core.ratelimit import RateGate
from app.graph.prompts import PLAIN_RULES, ROLE_PLAIN, ask, fence
from app.retrieval.store import ChunkStore

NOT_FOUND = "NOT_FOUND_IN_DOCUMENT"


def plain_rag(
    question: str,
    store: ChunkStore,
    llm: BaseChatModel,
    top_k: int = 3,
    gate: RateGate | None = None,
) -> str:
    passages = store.search(question, k=top_k)
    if not passages:
        return NOT_FOUND  # no model call: nothing was retrieved to answer from
    payload = f"Question: {question}\n" + "\n".join(fence(p) for p in passages)
    return ask(llm, ROLE_PLAIN, PLAIN_RULES, payload, gate).strip()
