"""Graph nodes for routing, handbook retrieval and document grading. Web search is in nodes_web.py."""

from app.graph.deps import Deps
from app.graph.parsing import parse_grade, parse_route
from app.graph.prompts import (
    DOC_GRADER_RULES,
    ROLE_DIRECT,
    ROLE_DOC_GRADER,
    ROLE_ROUTER,
    ask,
    direct_rules,
    doc_payload,
    router_rules,
)
from app.graph.state import AgentState
from app.retrieval.store import Passage


def route_question(state: AgentState, deps: Deps) -> dict:
    rules = router_rules(deps.settings.pdf_topic)
    raw = ask(deps.llm, ROLE_ROUTER, rules, state["question"], deps.gate, deadline=state.get("deadline"))
    return {"route": parse_route(raw).route, "trace": ["route_question"]}


def direct_answer(state: AgentState, deps: Deps) -> dict:
    rules = direct_rules(deps.settings.pdf_topic)
    reply = ask(deps.llm, ROLE_DIRECT, rules, state["question"], deps.gate, deadline=state.get("deadline")).strip()
    return {"reply": reply, "citations": [], "trace": ["direct_answer"]}


def retrieve(state: AgentState, deps: Deps) -> dict:
    passages = deps.store.search(state["query"], k=deps.settings.top_k)
    return {"passages": passages, "trace": ["retrieve"]}


def grade_documents(state: AgentState, deps: Deps) -> dict:
    kept: list[Passage] = []
    for passage in state.get("passages", []):
        # One small call per passage on the fast model: the highest-volume step in a run.
        payload = doc_payload(state["question"], passage)
        raw = ask(
            deps.fast_llm, ROLE_DOC_GRADER, DOC_GRADER_RULES, payload, deps.gate, deadline=state.get("deadline")
        )
        if parse_grade(raw).verdict == "yes":
            kept.append(passage)
    return {"evidence": kept, "trace": ["grade_documents"]}
