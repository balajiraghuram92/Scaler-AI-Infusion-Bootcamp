"""Run all ten patterns on one question with the real models, then score each answer with the RAG triad, the claim check and the cost."""

import argparse
from pathlib import Path

from app.config import CHUNK_MAX_CHARS
from app.core.llminfo import get_embeddings, get_llm
from app.evaluation.claims import claim_faithfulness
from app.evaluation.cost import price_from_env, result_cost_inr, within_cap
from app.evaluation.triad import aggregate, evaluate_triad, verdict
from app.ingest.loader import load_policies, load_question
from app.patterns import PATTERNS, run_pattern
from app.retrieval.build import build_retriever
from app.web.search import TavilyWebSearch

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the ten agentic RAG patterns on one question.")
    parser.add_argument("--policies", type=Path, default=FIXTURES / "policies", help="folder of .md files with front matter")
    parser.add_argument("--question", type=Path, default=FIXTURES / "question.json")
    parser.add_argument("--dim", type=int, default=512, help="embedding dimensions")
    parser.add_argument("--only", nargs="+", choices=list(PATTERNS), help="run only these patterns")
    args = parser.parse_args(argv)

    case = load_question(args.question)
    price_in, price_out = price_from_env()  # fails fast before any model call when a price is missing
    retriever = build_retriever(load_policies(args.policies), get_embeddings(dim=args.dim), CHUNK_MAX_CHARS)
    web = TavilyWebSearch.from_env()  # fails fast when TAVILY_API_KEY is missing
    model = get_llm(max_tokens=400)
    judge = get_llm(max_tokens=200)

    print(f"Question: {case.question}\n")
    for name in args.only or list(PATTERNS):
        result = run_pattern(name, case.question, retriever, model, web=web)
        report = aggregate(evaluate_triad(case.question, result.contexts, result.answer, judge))
        claims = claim_faithfulness(result.contexts, result.answer, judge)
        cost = result_cost_inr(result, price_in, price_out)
        facts = sum(1 for fact in case.key_facts if fact.lower() in result.answer.lower())
        failed = verdict(result, report)
        triad = "PASS" if not failed else "FAIL: " + ", ".join(failed)
        print(
            f"{name:<20} llm={result.llm_calls} search={result.retrieval_calls} "
            f"web={result.web_calls} abstain={result.abstained} "
            f"key_facts={facts}/{len(case.key_facts)} claims={claims:.2f} "
            f"cost=INR {cost} ({'within' if within_cap(cost) else 'over'} cap) triad={triad}"
        )
        if result.unknown_citations:
            print(f"  unknown citation ids: {', '.join(result.unknown_citations)}")
        if result.unsupported_figures:
            print(f"  figures in no context: {', '.join(result.unsupported_figures)}")
        print(f"  {result.answer}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
