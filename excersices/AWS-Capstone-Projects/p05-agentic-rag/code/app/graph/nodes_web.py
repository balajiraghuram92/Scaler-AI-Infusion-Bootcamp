"""Graph node for the web fallback. The graph calls the search; the model never does."""

from app.graph.deps import Deps
from app.graph.state import AgentState
from app.retrieval.store import Passage
from app.tools.web_search import WebSearchError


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
