"""Command-line entry point. Not covered by the offline tests: you run it by hand after setup.

Run from the code/ folder:
  python -m app.cli --simulate                       # no keys, no network
  python -m app.cli --ping                           # the configured LLM answers 'ok'
  python -m app.cli --ask "How much is overtime for a Mark II bike?"
  python -m app.cli --ask "What is the weather in Delhi today?"
  python -m app.cli --ask "..." --plain              # plain RAG baseline: one model call, no web
  python -m app.cli --chat                           # keep asking; the document loads once
"""

import argparse
from collections.abc import Iterator
from pathlib import Path

from dotenv import load_dotenv

from app.baseline import plain_rag
from app.core.answers_log import append_answer
from app.core.config import Settings
from app.core.llminfo import enquire_llm, get_fast_llm, get_llm
from app.core.ratelimit import RateGate
from app.graph.build import build_agent_graph
from app.graph.deps import Deps
from app.graph.runner import MAX_QUESTION_CHARS, answer_question, journey_line
from app.ingest.download import download_if_missing
from app.ingest.ingest import ingest_document
from app.ingest.readers import reader_for
from app.retrieval.memory_store import MemoryChunkStore
from app.simulate import main as simulate_main
from app.tools.tavily_search import TavilyWebSearch


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Agentic RAG over one document, with web fallback.")
    parser.add_argument("--ping", action="store_true", help="check that the configured LLM answers")
    parser.add_argument("--simulate", action="store_true", help="run the no-key simulator and exit")
    parser.add_argument("--ask", help="question to answer")
    parser.add_argument("--chat", action="store_true", help="keep asking questions until 'exit'")
    parser.add_argument("--plain", action="store_true", help="plain RAG baseline instead of the agent")
    args = parser.parse_args(argv)

    if args.ping:
        print(enquire_llm("Reply with the single word: ok"))
        return 0
    if args.simulate:
        return simulate_main([args.ask] if args.ask else None)
    if not (args.ask or args.chat):
        parser.error("give --ask 'question', --chat, --simulate or --ping")

    settings = Settings.from_env()
    doc = Path(settings.doc_path)
    if doc.suffix.lower() == ".pdf" and download_if_missing(settings.doc_url, doc):
        print(f"downloaded {doc}")
    store = MemoryChunkStore()
    print(f"loaded {ingest_document(doc, reader_for(doc), store)} passages from {doc.name}")

    llm = get_llm(max_tokens=400)
    gate = RateGate(settings.max_rpm)
    deps = Deps(
        llm=llm,
        fast_llm=get_fast_llm(max_tokens=200),
        store=store,
        web=TavilyWebSearch(max_results=settings.web_max_results),  # fails fast without TAVILY_API_KEY
        settings=settings,
        gate=gate,
    )
    graph = build_agent_graph(deps)
    for question in _questions(args):
        if args.plain:
            print(plain_rag(question, store, llm, settings.top_k, gate))
            continue
        if not question or len(question) > MAX_QUESTION_CHARS:  # say so; keep the chat going
            print(f"question must be 1 to {MAX_QUESTION_CHARS} characters")
            continue
        result = answer_question(graph, question, settings.run_deadline_s)  # config and provider errors are not hidden
        journey = journey_line(result)
        print(f"\n{result.reply}\n{journey}")
        append_answer(settings.answers_log, question, result.reply, journey)
    return 0


def _questions(args: argparse.Namespace) -> Iterator[str]:
    if not args.chat:
        yield args.ask
        return
    print("Chat mode. Type a question and press Enter. Type 'exit' to stop.")
    while True:
        question = input("\nYou: ").strip()
        if question.lower() in ("exit", "quit", ""):
            return
        yield question


if __name__ == "__main__":
    raise SystemExit(main())
