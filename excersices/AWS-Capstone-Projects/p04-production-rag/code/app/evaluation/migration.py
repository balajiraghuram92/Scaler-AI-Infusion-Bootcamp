"""Cutover gate for an embedding-model migration (course Module 12).

The candidate index is built next to the current one and evaluated on the same golden set. This gate
says whether the swap may happen. It refuses when any ranking metric falls by more than max_drop.
The backfill and the column swap itself need a live database and are not built (code/README.md).
"""

from pydantic import BaseModel

from app.evaluation.runner import EvalReport

_METRICS = ("recall_at_k", "mrr", "ndcg_at_k")


class CutoverDecision(BaseModel):
    allowed: bool
    reason: str


def decide_cutover(current: EvalReport, candidate: EvalReport, max_drop: float = 0.0) -> CutoverDecision:
    if current.k != candidate.k or current.answerable != candidate.answerable:
        raise ValueError("both reports must use the same k and the same golden set")
    drops = {name: getattr(current, name) - getattr(candidate, name) for name in _METRICS}
    worst = max(drops, key=lambda name: drops[name])
    if drops[worst] > max_drop + 1e-9:
        return CutoverDecision(
            allowed=False,
            reason=f"{worst} fell by {drops[worst]:.4f}, more than the allowed {max_drop:.4f}; keep the current index",
        )
    return CutoverDecision(allowed=True, reason="candidate is not worse on recall, MRR or nDCG")
