"""Command-line entry point. Not covered by the offline tests: you run it by hand after setup.

Run from the code/ folder:
  python -m app.cli --ping
  python -m app.cli --ask "How much is overtime for a Mark II bike?"
"""

import argparse
from pathlib import Path

from dotenv import load_dotenv

from app.core.config import Settings
from app.core.llminfo import enquire_llm, get_llm
from app.graph.build import build_agent_graph
from app.graph.deps import Deps
from app.graph.runner import answer_question
from app.ingest.ingest import ingest_document
from app.ingest.readers import reader_for
from app.retrieval.memory_store import MemoryChunkStore
from app.tools.tavily_search import TavilyWebSearch


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Agentic RAG over one handbook, with web fallback.")
    parser.add_argument("--ping", action="store_true", help="check that the configured LLM answers")
    parser.add_argument("--ask", help="question to answer")
    parser.add_argument(
        "--doc",
        type=Path,
        default=Path("tests/fixtures/ardenvale_handbook.md"),
        help="handbook to load: .md (fixture) or .pdf (needs pypdf)",
    )
    args = parser.parse_args(argv)

    if args.ping:
        print(enquire_llm("Reply with the single word: ok"))
        return 0
    if not args.ask:
        parser.error("give --ask 'question' or --ping")

    settings = Settings.from_env()
    store = MemoryChunkStore()
    count = ingest_document(args.doc, reader_for(args.doc), store)
    print(f"loaded {count} passages from {args.doc.name}")
    deps = Deps(
        llm=get_llm(max_tokens=400),
        store=store,
        web=TavilyWebSearch(max_results=settings.web_max_results),
        settings=settings,
    )
    result = answer_question(build_agent_graph(deps), args.ask)
    print(result.reply)
    print(f"route={result.route} rounds={result.rounds} trace={' > '.join(result.trace)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
