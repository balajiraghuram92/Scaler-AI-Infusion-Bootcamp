"""Deterministic citation check. It runs before the LLM graders and costs no model call.

It flags four things: no draft, a claim with no citation, a citation to a passage that is not in the
evidence (an invented id), and a claim whose terms mostly do not appear in the cited text.
The last one is the cheap first gate for an unsupported claim. The LLM grounding grader is the
semantic gate that runs after it.
"""

from collections.abc import Sequence

from app.core.text import content_terms, coverage
from app.graph.schemas import DraftAnswer
from app.retrieval.store import Passage


def find_citation_problems(
    draft: DraftAnswer | None,
    evidence: Sequence[Passage],
    min_coverage: float,
) -> list[str]:
    if draft is None:
        return ["draft could not be read"]
    if not draft.claims:
        return ["no claims: the passages were not used"]
    by_id = {passage.passage_id: passage for passage in evidence}
    problems: list[str] = []
    for index, claim in enumerate(draft.claims, start=1):
        if not claim.cites:
            problems.append(f"claim {index} has no citation")
            continue
        unknown = [cid for cid in claim.cites if cid not in by_id]
        if unknown:
            problems.append(f"claim {index} cites unknown id {', '.join(unknown)}")
            continue
        cited_text = " ".join(by_id[cid].text for cid in claim.cites)
        if coverage(content_terms(claim.text), cited_text) < min_coverage:
            problems.append(f"claim {index} is not supported by {', '.join(claim.cites)}")
    return problems
