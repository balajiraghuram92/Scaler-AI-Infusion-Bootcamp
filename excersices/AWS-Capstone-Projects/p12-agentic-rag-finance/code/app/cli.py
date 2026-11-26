"""Run all eight patterns on one question with the real models, then score each answer with the RAG triad."""

import argparse
from pathlib import Path

from app.config import CHUNK_MAX_CHARS
from app.core.llminfo import get_embeddings, get_llm
from app.evaluation.triad import aggregate, evaluate_triad, verdict
from app.ingest.loader import load_policies, load_question
from app.patterns import PATTERNS, run_pattern
from app.retrieval.build import build_retriever
from app.web.search import TavilyWebSearch

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the eight agentic RAG patterns on one question.")
    parser.add_argument("--policies", type=Path, default=FIXTURES / "policies")
    parser.add_argument("--question", type=Path, default=FIXTURES / "question.json")
    parser.add_argument("--dim", type=int, default=512, help="embedding dimensions")
    args = parser.parse_args(argv)

    case = load_question(args.question)
    retriever = build_retriever(load_policies(args.policies), get_embeddings(dim=args.dim), CHUNK_MAX_CHARS)
    web = TavilyWebSearch.from_env()  # fails fast when TAVILY_API_KEY is missing
    model = get_llm(max_tokens=400)
    judge = get_llm(max_tokens=200)

    print(f"Question: {case.question}\n")
    for name in PATTERNS:
        result = run_pattern(name, case.question, retriever, model, web=web)
        report = aggregate(evaluate_triad(case.question, result.contexts, result.answer, judge))
        facts = sum(1 for fact in case.key_facts if fact.lower() in result.answer.lower())
        failed = verdict(result, report)
        triad = "PASS" if not failed else "FAIL: " + ", ".join(failed)
        print(
            f"{name:<20} llm={result.llm_calls} search={result.retrieval_calls} "
            f"web={result.web_calls} abstain={result.abstained} "
            f"key_facts={facts}/{len(case.key_facts)} triad={triad}"
        )
        if result.unknown_citations:
            print(f"  unknown citation ids: {', '.join(result.unknown_citations)}")
        print(f"  {result.answer}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
