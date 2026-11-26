"""Run the analysis on one company file and print the PortfolioView as JSON.

Usage (from the code/ folder): python -m app.cli tests/fixtures/kestrel_financials.json
This makes five real LLM calls, so it needs the .env values. The offline tests do not.
"""

import asyncio
import json
import sys
from pathlib import Path

from app.core.llminfo import get_llm
from app.graph import build_graph


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python -m app.cli <company.json>", file=sys.stderr)
        return 2
    payload = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    graph = build_graph(get_llm())
    state = asyncio.run(graph.ainvoke({"company": payload}))
    print(state["portfolio"].model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
