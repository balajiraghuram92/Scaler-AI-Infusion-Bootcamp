"""Citation check: every body paragraph needs at least one [S#] that exists in the source list.

Pure function. The LLM never decides whether a citation is valid.
"""

from __future__ import annotations

import re

from app.core.schemas import CitationReport

CITE_RE = re.compile(r"\[(S\d+)\]")


def split_body_paragraphs(draft: str) -> list[str]:
    """Blank-line blocks, minus headings (blocks that start with '#')."""
    blocks = re.split(r"\n\s*\n", draft.strip())
    return [b.strip() for b in blocks if b.strip() and not b.lstrip().startswith("#")]


def check_citations(draft: str, source_ids: set[str]) -> CitationReport:
    paragraphs = split_body_paragraphs(draft)
    if not paragraphs:
        return CitationReport(ok=False)  # an empty draft cannot pass
    uncited: list[int] = []
    unknown: set[str] = set()
    for index, paragraph in enumerate(paragraphs, start=1):
        found = CITE_RE.findall(paragraph)
        unknown.update(cid for cid in found if cid not in source_ids)
        if not any(cid in source_ids for cid in found):
            uncited.append(index)
    ok = not uncited and not unknown
    return CitationReport(ok=ok, uncited_paragraphs=uncited, unknown_ids=sorted(unknown))
