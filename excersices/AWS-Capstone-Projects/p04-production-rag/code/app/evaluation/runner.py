"""Offline retrieval evaluation over a labelled question file (tests/fixtures/eval_questions.json).

retrieve(tenant_id, question, k) must return ranked document ids. Unanswerable questions (answerable
false, no relevant docs) are counted but do not change the ranking metrics; refusal is measured
live with refusal_accuracy. The CLI at the bottom uses the real service, so it needs the live environment.
"""

import json
from collections.abc import Callable, Sequence
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

from app.evaluation.metrics import context_precision, ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank

RetrieveDocs = Callable[[str, str, int], list[str]]


class EvalCase(BaseModel):
    case_id: str
    tenant_id: str
    question: str = Field(min_length=3)
    question_type: str = "other"
    answerable: bool = True
    relevant_doc_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _labels_match_answerability(self) -> "EvalCase":
        if self.answerable and not self.relevant_doc_ids:
            raise ValueError(f"{self.case_id}: an answerable case needs relevant_doc_ids")
        if not self.answerable and self.relevant_doc_ids:
            raise ValueError(f"{self.case_id}: an unanswerable case must have no relevant_doc_ids")
        return self


class EvalReport(BaseModel):
    cases: int
    answerable: int
    unanswerable: int
    k: int
    recall_at_k: float
    precision_at_k: float
    mrr: float
    ndcg_at_k: float
    context_precision: float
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
    answerable = [case for case in cases if case.answerable]
    if not answerable:
        raise ValueError("no answerable cases: ranking metrics need at least one")
    recalls: list[float] = []
    precisions: list[float] = []
    reciprocal: list[float] = []
    ndcgs: list[float] = []
    contexts: list[float] = []
    misses: list[str] = []
    for case in answerable:
        ranked = dedupe(retrieve(case.tenant_id, case.question, k))
        relevant = set(case.relevant_doc_ids)
        recall = recall_at_k(ranked, relevant, k)
        recalls.append(recall)
        precisions.append(precision_at_k(ranked, relevant, k))
        reciprocal.append(reciprocal_rank(ranked, relevant))
        ndcgs.append(ndcg_at_k(ranked, relevant, k))
        contexts.append(context_precision(ranked, relevant))
        if recall == 0.0:
            misses.append(case.case_id)
    n = len(answerable)
    return EvalReport(
        cases=len(cases),
        answerable=n,
        unanswerable=len(cases) - n,
        k=k,
        recall_at_k=round(sum(recalls) / n, 4),
        precision_at_k=round(sum(precisions) / n, 4),
        mrr=round(sum(reciprocal) / n, 4),
        ndcg_at_k=round(sum(ndcgs) / n, 4),
        context_precision=round(sum(contexts) / n, 4),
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
