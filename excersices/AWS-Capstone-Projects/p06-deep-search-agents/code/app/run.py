"""Entry point. run_research(brief, deps) runs the graph and returns a RunResult. build_default_deps() wires the live
model, Tavily and httpx; the offline tests never call it.

CLI (live, needs .env): python -m app.run "<due-diligence brief>"
"""
import asyncio
import sys

from app.config import (
    as_of_from_env,
    budget_from_env,
    max_age_days_from_env,
    trust_config_path_from_env,
)
from app.core.llminfo import get_llm
from app.graph.build import build_diligence_graph
from app.graph.deps import Deps
from app.results import RunResult
from app.sources.domains import load_trust_config
from app.tools.fetch import HttpxFetchTool
from app.tools.search import TavilySearchTool

MAX_BRIEF_CHARS = 1000


async def run_research(brief: str, deps: Deps) -> RunResult:
    text = brief.strip()
    if not text or len(text) > MAX_BRIEF_CHARS:
        raise ValueError(f"brief must be 1 to {MAX_BRIEF_CHARS} characters")
    graph = build_diligence_graph(deps)
    final = await graph.ainvoke({"brief": text, "started_at": deps.clock()})
    return final["result"]


def build_default_deps() -> Deps:
    trust = load_trust_config(trust_config_path_from_env())
    return Deps(
        llm=get_llm(max_tokens=600),
        search=TavilySearchTool(),
        fetch=HttpxFetchTool(trust),
        trust=trust,
        as_of=as_of_from_env(),
        budget=budget_from_env(),
        max_age_days=max_age_days_from_env(),
    )


def main() -> None:
    brief = " ".join(sys.argv[1:]).strip()
    if not brief:
        raise SystemExit('usage: python -m app.run "<due-diligence brief>"')
    result = asyncio.run(run_research(brief, build_default_deps()))
    print(result.report_md)


if __name__ == "__main__":
    main()
