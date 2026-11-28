"""Numbered references for the finished article (scope row S66). Pure functions: no LLM, no I/O.

The draft keeps its [S#] markers, because the citation check reads them. The article file gets [n] markers
and a "References" list. Numbers follow the first appearance outside code fences, so the same draft always
gets the same numbers. A marker whose id is not a source is left as it is and is not listed.
"""

from __future__ import annotations

from app.core.schemas import TrustedSource
from app.tools.citations import CITE_RE


def cited_ids_in_order(draft: str) -> list[str]:
    """Source ids in the order they first appear in the body (fenced blocks skipped)."""
    seen: list[str] = []
    in_fence = False
    for line in draft.split("\n"):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for cid in CITE_RE.findall(line):
            if cid not in seen:
                seen.append(cid)
    return seen


def number_citations(draft: str, sources: list[TrustedSource]) -> str:
    """Return the article text: [S#] becomes [n], and a References list follows the body."""
    by_id = {source.id: source for source in sources}
    order = [cid for cid in cited_ids_in_order(draft) if cid in by_id]
    if not order:
        return draft
    number = {cid: n for n, cid in enumerate(order, start=1)}
    body = "\n".join(_renumber_line(line, number, in_fence) for line, in_fence in _lines_with_fence_state(draft))
    entries = [f"{number[cid]}. {_label(by_id[cid])}" for cid in order]
    return body.rstrip() + "\n\n## References\n\n" + "\n".join(entries) + "\n"


def _lines_with_fence_state(draft: str) -> list[tuple[str, bool]]:
    """Each line with True when it sits inside a fenced block (the fence lines count as inside)."""
    result: list[tuple[str, bool]] = []
    in_fence = False
    for line in draft.split("\n"):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            result.append((line, True))
        else:
            result.append((line, in_fence))
    return result


def _renumber_line(line: str, number: dict[str, int], in_fence: bool) -> str:
    if in_fence:
        return line
    return CITE_RE.sub(lambda m: f"[{number[m.group(1)]}]" if m.group(1) in number else m.group(0), line)


def _label(source: TrustedSource) -> str:
    title = source.title.strip() or source.url
    return f"{title}. {source.url}"
