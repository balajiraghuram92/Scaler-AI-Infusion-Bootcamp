"""Entry point. Builds the real dependencies from .env and runs one question: python -m app.run "question"."""
import sys
from dataclasses import dataclass

from app.config import as_of_from_env, budget_from_env, max_age_days_from_env
from app.core.llminfo import get_llm
from app.graph.build import build_research_graph
from app.graph.deps import Deps
from app.graph.state import ResearchState
from app.schemas import Source, Withheld, check_question
from app.tools.search import TavilySearchTool


@dataclass(frozen=True)
class RunResult:
    memo: str
    sources: list[Source]
    withheld: list[Withheld]
    budget_notes: list[str]
    status: str  # "complete", "stopped: timeout", "stopped early by the budget; ...", ...


def run_research(question: str, deps: Deps) -> RunResult:
    question = check_question(question)  # F1: 1 to 500 characters, checked before any call
    graph = build_research_graph(deps)
    initial: ResearchState = {
        "question": question,
        "started_at": deps.clock(),
        "hits": [],
        "searched": [],
        "errors": [],
        "budget_notes": [],
    }
    out = graph.invoke(initial)
    return RunResult(
        memo=out["memo"],
        sources=out.get("sources", []),
        withheld=out.get("withheld", []),
        budget_notes=out.get("budget_notes", []),
        status=out["status"],
    )


def build_default_deps() -> Deps:
    return Deps(
        llm=get_llm(max_tokens=600),
        search=TavilySearchTool(),
        as_of=as_of_from_env(),
        budget=budget_from_env(),
        max_age_days=max_age_days_from_env(),
    )


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print('usage: python -m app.run "your research question"', file=sys.stderr)
        return 2
    print(run_research(" ".join(argv[1:]), build_default_deps()).memo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
