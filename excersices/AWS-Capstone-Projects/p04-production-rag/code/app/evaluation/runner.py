"""Offline retrieval evaluation over a labelled question file (tests/fixtures/eval_questions.json).

retrieve(tenant_id, question, k) must return ranked document ids. The CLI at the bottom uses the
real service, so it needs the live environment. The tests use the in-memory store instead.
"""

import json
from collections.abc import Callable, Sequence
from pathlib import Path

from pydantic import BaseModel, Field

from app.evaluation.metrics import ndcg_at_k, recall_at_k, reciprocal_rank

RetrieveDocs = Callable[[str, str, int], list[str]]


class EvalCase(BaseModel):
    case_id: str
    tenant_id: str
    question: str = Field(min_length=3)
    relevant_doc_ids: list[str] = Field(min_length=1)


class EvalReport(BaseModel):
    cases: int
    k: int
    recall_at_k: float
    mrr: float
    ndcg_at_k: float
    misses: list[str]


def load_cases(path: Path) -> list[EvalCase]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [EvalCase.model_validate(item) for item in raw]


def dedupe(doc_ids: Sequence[str]) -> list[str]:
    """Several chunks of one doc count once. Keeps first-seen order."""
    unique: list[str] = []
    for doc_id in doc_ids:
        if doc_id not in unique:
            unique.append(doc_id)
    return unique


def evaluate(cases: Sequence[EvalCase], retrieve: RetrieveDocs, k: int = 3) -> EvalReport:
    if not cases:
        raise ValueError("no eval cases were given")
    recalls: list[float] = []
    reciprocal: list[float] = []
    ndcgs: list[float] = []
    misses: list[str] = []
    for case in cases:
        ranked = dedupe(retrieve(case.tenant_id, case.question, k))
        relevant = set(case.relevant_doc_ids)
        recall = recall_at_k(ranked, relevant, k)
        recalls.append(recall)
        reciprocal.append(reciprocal_rank(ranked, relevant))
        ndcgs.append(ndcg_at_k(ranked, relevant, k))
        if recall == 0.0:
            misses.append(case.case_id)
    n = len(cases)
    return EvalReport(
        cases=n,
        k=k,
        recall_at_k=round(sum(recalls) / n, 4),
        mrr=round(sum(reciprocal) / n, 4),
        ndcg_at_k=round(sum(ndcgs) / n, 4),
        misses=misses,
    )


def _cli() -> None:
    from app.main import build_service_from_env

    service = build_service_from_env()
    fixture = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "eval_questions.json"
    report = evaluate(
        load_cases(fixture),
        lambda tenant, question, k: [c.doc_id for c in service.retrieve(tenant, question, k)],
        k=3,
    )
    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    _cli()
