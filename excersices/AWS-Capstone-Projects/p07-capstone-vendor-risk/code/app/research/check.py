"""Open-web checks on a vendor. The verdict is computed here, never by a model.

Rules, for each check, over the hits the search client returns:
1. A hit counts only if it is dated, published within 24 months before as_of (inclusive), not after
   as_of, and on a trusted domain (trusted_domains.json).
2. A supporting phrase found in a counting hit is a citation for "verified".
   A contradicting phrase found in a counting hit is a citation for "contradicted".
3. Contradicted wins over verified. A risk assessor reads the conservative answer first.
4. Anything else is "unknown".

A quote is the sentence that holds the phrase, cut from the hit text. It is kept only while it
still appears verbatim in that text. The guard stays for quotes produced some other way later.

Budget: at most budget.max_searches searches and budget.max_pages hits read (each hit is a page, 27 Nov).
Before each search the limits and the wall-clock limit are checked.
A stop is recorded in CheckRun.stopped_reason, the checks that did not run come back "unknown",
and nothing is raised.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.research.catalog import (
    CheckDef,
    check_query,
    is_trusted_url,
    load_checks,
    load_trusted_domains,
    months_before,
)
from app.research.quotes import is_verbatim, sentence_with
from app.research.search import SearchClient
from app.schemas import Budget, Citation, SearchHit, Vendor, VendorCheck

WINDOW_MONTHS = 24
MAX_RESULTS = 5
STOP_SEARCH_CAP = "search cap"
STOP_PAGE_CAP = "page cap"
STOP_WALL_CLOCK = "wall-clock limit"

CheckVerdict = Literal["verified", "contradicted", "unknown"]


class CheckRun(BaseModel):
    """What one pass over the checks produced. stopped_reason is None when every check ran."""

    checks: list[VendorCheck] = Field(default_factory=list)
    searches_used: int = 0
    pages_used: int = 0  # hits actually read; never above budget.max_pages
    stopped_reason: str | None = None


def run_checks(
    vendor: Vendor,
    client: SearchClient,
    *,
    as_of: date,
    budget: Budget,
    clock: Callable[[], float] = time.monotonic,
) -> CheckRun:
    """Run every fixed check, stopping early at the budget. The clock is injectable for tests."""
    trusted = load_trusted_domains()
    window_start = months_before(as_of, WINDOW_MONTHS)
    started = clock()
    run = CheckRun()
    for spec in load_checks():
        if run.stopped_reason is None:
            run.stopped_reason = _budget_stop(run, started, clock, budget)
        if run.stopped_reason is not None:
            run.checks.append(_result(spec, "unknown", [], as_of))
            continue
        room = budget.max_pages - run.pages_used  # at least 1 here, because the page cap stops the run at 0
        hits = client.search(check_query(vendor, spec), min(MAX_RESULTS, room))[:room]
        run.searches_used += 1
        run.pages_used += len(hits)
        run.checks.append(_verdict(spec, hits, trusted, window_start, as_of))
    return run


def _budget_stop(run: CheckRun, started: float, clock: Callable[[], float], budget: Budget) -> str | None:
    if run.searches_used >= budget.max_searches:
        return STOP_SEARCH_CAP
    if run.pages_used >= budget.max_pages:
        return STOP_PAGE_CAP
    if clock() - started >= budget.timeout_s:
        return STOP_WALL_CLOCK
    return None


def _verdict(
    spec: CheckDef,
    hits: list[SearchHit],
    trusted: frozenset[str],
    window_start: date,
    as_of: date,
) -> VendorCheck:
    supports: list[Citation] = []
    contradicts: list[Citation] = []
    for hit in hits:
        if not _counts(hit, trusted, window_start, as_of):
            continue
        supports += _citations(hit, spec.supports)
        contradicts += _citations(hit, spec.contradicts)
    if contradicts:
        verdict: CheckVerdict = "contradicted"
    elif supports:
        verdict = "verified"
    else:
        verdict = "unknown"
    return _result(spec, verdict, _unique(contradicts + supports), as_of)


def _counts(hit: SearchHit, trusted: frozenset[str], window_start: date, as_of: date) -> bool:
    """Dated, inside the 24-month window, not after as_of, and on a trusted domain."""
    if hit.published is None:
        return False
    if not window_start <= hit.published <= as_of:
        return False
    return is_trusted_url(hit.url, trusted)


def _citations(hit: SearchHit, phrases: list[str]) -> list[Citation]:
    found: list[Citation] = []
    for phrase in phrases:
        quote = sentence_with(hit.text, phrase)
        if quote is not None and is_verbatim(quote, hit.text):
            found.append(Citation(source_url=hit.url, source_date=hit.published, quote=quote))
    return found


def _unique(citations: list[Citation]) -> list[Citation]:
    seen: dict[tuple[str, str], Citation] = {}
    for citation in citations:
        seen.setdefault((citation.source_url, citation.quote), citation)
    return list(seen.values())


def _result(spec: CheckDef, verdict: CheckVerdict, citations: list[Citation], as_of: date) -> VendorCheck:
    return VendorCheck(
        check_id=spec.check_id,
        question=spec.question,
        verdict=verdict,
        citations=citations,
        as_of=as_of,
    )
