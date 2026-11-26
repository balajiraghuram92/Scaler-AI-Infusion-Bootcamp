"""Graph nodes for routing, handbook retrieval, document grading and the web fallback."""

from app.graph.deps import Deps
from app.graph.parsing import parse_grade, parse_route
from app.graph.prompts import (
    DIRECT_RULES,
    DOC_GRADER_RULES,
    ROLE_DIRECT,
    ROLE_DOC_GRADER,
    ROLE_ROUTER,
    ROUTER_RULES,
    ask,
    doc_payload,
)
from app.graph.state import AgentState
from app.retrieval.store import Passage
from app.tools.web_search import WebSearchError


def route_question(state: AgentState, deps: Deps) -> dict:
    raw = ask(deps.llm, ROLE_ROUTER, ROUTER_RULES, state["question"])
    return {"route": parse_route(raw).route, "trace": ["route_question"]}


def direct_answer(state: AgentState, deps: Deps) -> dict:
    reply = ask(deps.llm, ROLE_DIRECT, DIRECT_RULES, state["question"]).strip()
    return {"reply": reply, "citations": [], "trace": ["direct_answer"]}


def retrieve(state: AgentState, deps: Deps) -> dict:
    passages = deps.store.search(state["query"], k=deps.settings.top_k)
    return {"passages": passages, "trace": ["retrieve"]}


def grade_documents(state: AgentState, deps: Deps) -> dict:
    kept: list[Passage] = []
    for passage in state.get("passages", []):
        raw = ask(deps.llm, ROLE_DOC_GRADER, DOC_GRADER_RULES, doc_payload(state["question"], passage))
        if parse_grade(raw).verdict == "yes":
            kept.append(passage)
    return {"evidence": kept, "trace": ["grade_documents"]}


def web_search(state: AgentState, deps: Deps) -> dict:
    try:
        results = deps.web.search(state["query"])[: deps.settings.web_max_results]
    except WebSearchError:
        results = []  # a failed search is the same as no results, so the loop can refuse honestly
    web_passages = [
        Passage(passage_id=f"w{n}", source=result.url, text=result.content or result.title, page=None)
        for n, result in enumerate(results, start=1)
    ]
    return {
        "evidence": [*state.get("evidence", []), *web_passages],
        "web_used": True,
        "trace": ["web_search"],
    }
