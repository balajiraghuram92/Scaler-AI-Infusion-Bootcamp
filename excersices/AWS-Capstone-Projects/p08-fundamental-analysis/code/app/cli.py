"""Run the analysis on one company file. Prints the PortfolioView as JSON, or the text brief with --brief.

--trace prints each node to stderr as it finishes. If the five analysts all print before portfolio_manager,
they ran together (P11 check, site section 4.2).

Usage (from the code/ folder):
  python -m app.cli tests/fixtures/kestrel_financials.json
  python -m app.cli --brief --trace tests/fixtures/kestrel_financials.json
This makes six real LLM calls (five lenses and the PM), so it needs the .env values. The offline tests inject
a fake through make_llm, so they need no keys.
"""

import asyncio
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel

from app.brief import render_brief
from app.core.llminfo import get_llm
from app.graph import build_graph
from app.reports import PortfolioView
from app.schemas import CompanyFinancials

FLAGS = ("--brief", "--trace")


async def _run(graph: Any, payload: dict, trace: bool) -> tuple[PortfolioView | None, CompanyFinancials | None]:
    view: PortfolioView | None = None
    financials: CompanyFinancials | None = None
    async for event in graph.astream({"company": payload}, stream_mode="updates"):
        for node, update in event.items():
            if trace:
                print(f"finished: {node}", file=sys.stderr)
            update = update or {}
            financials = update.get("financials", financials)
            view = update.get("portfolio", view)
    return view, financials


def main(argv: list[str], make_llm: Callable[[], BaseChatModel] = get_llm) -> int:
    args = argv[1:]
    paths = [arg for arg in args if not arg.startswith("--")]
    unknown = [arg for arg in args if arg.startswith("--") and arg not in FLAGS]
    if len(paths) != 1 or unknown:
        print("usage: python -m app.cli [--brief] [--trace] <company.json>", file=sys.stderr)
        return 2
    payload = json.loads(Path(paths[0]).read_text(encoding="utf-8"))
    graph = build_graph(make_llm())
    view, financials = asyncio.run(_run(graph, payload, "--trace" in args))
    if view is None:
        print("no portfolio view was produced", file=sys.stderr)
        return 1
    print(render_brief(view, financials) if "--brief" in args else view.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
