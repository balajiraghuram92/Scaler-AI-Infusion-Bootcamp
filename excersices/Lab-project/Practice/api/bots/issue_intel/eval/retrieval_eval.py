"""Retrieval evaluation over the 10-question golden set (Recall@5, MRR, citation validity, leakage=0)."""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from pathlib import Path

from pydantic import BaseModel

from bots.issue_intel.rag.retriever import IssueIntelRetriever
from bots.issue_intel.rag.schemas import CorpusRecord, Scope, load_corpus
from bots.issue_intel.rag.store import EMBED_DIM, HashEmbeddings, InMemoryCorpusStore
from bots.issue_intel.rag.synthesizer import synthesize_per_scope

GOLDEN_PATH = Path(__file__).resolve().parent / "retrieval_golden.json"


class GoldenQuestion(BaseModel):
    qid: str
    question: str
    allowed_scopes: list[Scope]
    expected_ids: list[str]
    forbidden_ids: list[str] = []


class RetrievalEvalReport(BaseModel):
    questions: int
    recall_at_5: float
    mrr: float
    citation_validity: float
    leakage_count: int


# PATCH-POINT CA5-a: retrieval metric definitions (Recall@5, MRR, citation validity, leakage).
def recall_at_k(retrieved_ids: Sequence[str], expected_ids: Sequence[str], k: int = 5) -> float:
    """Fraction of `expected_ids` appearing in the top-`k` retrieved IDs."""
    if not expected_ids:
        return 1.0
    top = set(retrieved_ids[:k])
    hits = sum(1 for eid in expected_ids if eid in top)
    return hits / len(expected_ids)


def reciprocal_rank(retrieved_ids: Sequence[str], expected_ids: Sequence[str]) -> float:
    """1 / rank (1-indexed) of the first expected record in `retrieved_ids`, or 0.0 if none."""
    wanted = set(expected_ids)
    for rank, rid in enumerate(retrieved_ids, start=1):
        if rid in wanted:
            return 1.0 / rank
    return 0.0


def count_leakage(
    records: Sequence[CorpusRecord],
    allowed_scopes: Iterable[str],
    forbidden_ids: Iterable[str] = (),
) -> int:
    """Count any record whose scope is outside `allowed_scopes` or explicitly forbidden."""
    allowed = set(allowed_scopes)
    forbidden = set(forbidden_ids)
    return sum(1 for rec in records if rec.scope not in allowed or rec.record_id in forbidden)


def load_retrieval_golden(path: Path | str = GOLDEN_PATH) -> list[GoldenQuestion]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [GoldenQuestion.model_validate(row) for row in data["questions"]]


def run_retrieval_eval(
    retriever: IssueIntelRetriever | None = None,
    golden: Sequence[GoldenQuestion] | None = None,
) -> RetrievalEvalReport:
    """Run the 10-question retrieval + citation + leakage evaluation offline."""
    if retriever is None:
        corpus = load_corpus()
        embedder = HashEmbeddings(dim=EMBED_DIM)
        store = InMemoryCorpusStore(dim=EMBED_DIM)
        store.ingest(corpus, embedder.embed_documents([f"{r.title}\n{r.text}" for r in corpus]), "hash-embed-768")
        retriever = IssueIntelRetriever(store, embedder, embedding_model="hash-embed-768")

    questions = list(golden) if golden is not None else load_retrieval_golden()
    recalls: list[float] = []
    rrs: list[float] = []
    valid_cites = 0
    total_cites = 0
    leakage = 0

    for q in questions:
        scopes = frozenset(q.allowed_scopes)
        records = retriever.retrieve(q.question, scopes, top_k=5, lineage_hops=1)
        retrieved_ids = [r.record_id for r in records]
        recalls.append(recall_at_k(retrieved_ids, q.expected_ids, k=5))
        rrs.append(reciprocal_rank(retrieved_ids, q.expected_ids))
        leakage += count_leakage(records, scopes, q.forbidden_ids)

        synthesis = synthesize_per_scope(q.question, records, scopes, llm=None)
        allowed_cited = set(synthesis.retrieved_ids)
        for sec in synthesis.sections:
            for cite in sec.citations:
                total_cites += 1
                if cite.record_id in allowed_cited and cite.scope == sec.scope:
                    valid_cites += 1

    n = len(questions) or 1
    return RetrievalEvalReport(
        questions=len(questions),
        recall_at_5=round(sum(recalls) / n, 4),
        mrr=round(sum(rrs) / n, 4),
        citation_validity=round(valid_cites / total_cites, 4) if total_cites else 1.0,
        leakage_count=leakage,
    )
