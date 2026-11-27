"""The control flow of the agent as a LangGraph StateGraph. Read this file to see every path."""

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.graph.deps import Deps
from app.graph.nodes_answer import (
    finalize,
    generate,
    grade_answer,
    grade_grounding,
    refuse,
    verify_citations,
)
from app.graph.nodes_route import direct_answer, grade_documents, retrieve, route_question
from app.graph.nodes_web import web_search
from app.graph.state import AgentState


def after_route(state: AgentState) -> str:
    return {"pdf": "retrieve", "web": "web_search", "direct": "direct_answer"}[state["route"]]


def build_agent_graph(deps: Deps) -> CompiledStateGraph:
    settings = deps.settings

    def after_grading(state: AgentState) -> str:
        enough = len(state.get("evidence", [])) >= settings.min_relevant
        return "generate" if enough else "web_search"

    def after_web(state: AgentState) -> str:
        return "generate" if state.get("evidence") else "refuse"

    def retry_or_refuse(state: AgentState) -> str:
        """Every failed check ends here: stop at the cap, widen once with web search, or regenerate."""
        if state.get("rounds", 0) >= settings.max_rounds:
            return "refuse"
        if state.get("route") == "pdf" and not state.get("web_used"):
            return "web_search"
        return "generate"

    def after_citations(state: AgentState) -> str:
        return retry_or_refuse(state) if state.get("problems") else "grade_grounding"

    def after_grounding(state: AgentState) -> str:
        return "grade_answer" if state.get("grounded") else retry_or_refuse(state)

    def after_answer(state: AgentState) -> str:
        return "finalize" if state.get("answers_question") else retry_or_refuse(state)

    builder = StateGraph(AgentState)
    builder.add_node("route_question", lambda s: route_question(s, deps))
    builder.add_node("direct_answer", lambda s: direct_answer(s, deps))
    builder.add_node("retrieve", lambda s: retrieve(s, deps))
    builder.add_node("grade_documents", lambda s: grade_documents(s, deps))
    builder.add_node("web_search", lambda s: web_search(s, deps))
    builder.add_node("generate", lambda s: generate(s, deps))
    builder.add_node("verify_citations", lambda s: verify_citations(s, deps))
    builder.add_node("grade_grounding", lambda s: grade_grounding(s, deps))
    builder.add_node("grade_answer", lambda s: grade_answer(s, deps))
    builder.add_node("finalize", lambda s: finalize(s, deps))
    builder.add_node("refuse", lambda s: refuse(s, deps))

    builder.add_edge(START, "route_question")
    builder.add_conditional_edges(
        "route_question",
        after_route,
        {"retrieve": "retrieve", "web_search": "web_search", "direct_answer": "direct_answer"},
    )
    builder.add_edge("direct_answer", END)
    builder.add_edge("retrieve", "grade_documents")
    builder.add_conditional_edges(
        "grade_documents", after_grading, {"generate": "generate", "web_search": "web_search"}
    )
    builder.add_conditional_edges(
        "web_search", after_web, {"generate": "generate", "refuse": "refuse"}
    )
    builder.add_edge("generate", "verify_citations")
    builder.add_conditional_edges(
        "verify_citations",
        after_citations,
        {
            "grade_grounding": "grade_grounding",
            "web_search": "web_search",
            "generate": "generate",
            "refuse": "refuse",
        },
    )
    builder.add_conditional_edges(
        "grade_grounding",
        after_grounding,
        {
            "grade_answer": "grade_answer",
            "web_search": "web_search",
            "generate": "generate",
            "refuse": "refuse",
        },
    )
    builder.add_conditional_edges(
        "grade_answer",
        after_answer,
        {"finalize": "finalize", "web_search": "web_search", "generate": "generate", "refuse": "refuse"},
    )
    builder.add_edge("finalize", END)
    builder.add_edge("refuse", END)
    return builder.compile()
