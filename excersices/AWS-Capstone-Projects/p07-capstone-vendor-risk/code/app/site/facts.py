"""Turn accepted pages and visible internal rows into one fact per field, and record every drop.

Order: screen each page (gates.py), drop copies of a page already seen (counted once), keep only verbatim quotes,
then merge. Merge keeps the best fact per field: higher evidence first (documented > third_party > claimed), then the
newer date. A different value that loses is recorded as a drop, so the report can show the conflict.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from datetime import date
from typing import Any

from app.site.gates import KIND_EVIDENCE, screen_page
from app.site.types import Drop, Fact, Page, SiteVendor

EVIDENCE_RANK = {"documented": 3, "third_party": 2, "claimed": 1}
# Reference default (DESIGN section 12): the same 24-month window the v1 vendor checks use. Not a site figure.
DEFAULT_MAX_AGE_DAYS = 730
REASONS = {
    "identity gate": "not on an official domain and does not name the legal entity",
    "quarantine": "addresses the AI or carries an instruction; removed whole",
    "dropped": "rumour or unnamed source",
}


def _visible(access: list[str], groups: list[str]) -> bool:
    return "all" in access or bool(set(access) & set(groups))


def _ordinal(day: date | None) -> int:
    return day.toordinal() if day else 0


def merge(candidates: list[Fact]) -> tuple[dict[str, Fact], list[Drop]]:
    """One fact per field. Ties on evidence and date keep the first by source id, so the result is stable."""
    ordered = sorted(candidates, key=lambda f: (-EVIDENCE_RANK[f.evidence], -_ordinal(f.date), f.source_id))
    best: dict[str, Fact] = {}
    drops: list[Drop] = []
    for fact in ordered:
        kept = best.get(fact.field)
        if kept is None:
            best[fact.field] = fact
        elif kept.value != fact.value:
            drops.append(Drop(
                source_id=fact.source_id, catch="dropped",
                reason=f"{fact.field}: {fact.evidence} from {fact.date} lost to {kept.source_id} "
                       f"({kept.evidence} from {kept.date})",
            ))
    return best, drops


def flag_stale(
    facts: dict[str, Fact], as_of: date, max_age_days: int = DEFAULT_MAX_AGE_DAYS
) -> dict[str, Fact]:
    """Stamp every fact with as_of and flag it stale when its source date is older than max_age_days, or missing.

    Flags only: no verdict changes here. The rules decide what a stale fact means (DESIGN section 12).
    """
    if max_age_days < 1:
        raise ValueError("max_age_days must be at least 1")
    out: dict[str, Fact] = {}
    for field, fact in facts.items():
        stale = fact.date is None or (as_of - fact.date).days > max_age_days
        out[field] = fact.model_copy(update={"as_of": as_of, "stale": stale})
    return out


def extract_facts(
    vendor: SiteVendor,
    pages: list[Page],
    *,
    groups: list[str],
    internal: list[dict[str, Any]],
    as_of: date,
    classifier: Callable[[str], bool] | None = None,
    max_age_days: int = DEFAULT_MAX_AGE_DAYS,
) -> tuple[dict[str, Fact], list[Drop]]:
    drops: list[Drop] = []
    candidates: list[Fact] = []
    seen: dict[str, str] = {}  # sha256 of the normalised text -> the page that first had it
    for page in pages:
        if page.vendor_id != vendor.vendor_id:
            continue
        catch = screen_page(page, vendor, classifier)
        if catch is not None:
            drops.append(Drop(source_id=page.page_id, catch=catch, reason=REASONS[catch]))
            continue
        digest = hashlib.sha256(" ".join(page.text.split()).encode("utf-8")).hexdigest()
        if digest in seen:
            drops.append(Drop(source_id=page.page_id, catch="dropped", reason=f"copy of {seen[digest]}; counted once"))
            continue
        seen[digest] = page.page_id
        for claim in page.claims:
            if claim.quote not in page.text:
                drops.append(Drop(source_id=page.page_id, catch="dropped", reason=f"{claim.field}: quote is not verbatim"))
                continue
            candidates.append(Fact(
                field=claim.field, value=claim.value, evidence=KIND_EVIDENCE[page.kind],
                source_id=page.page_id, url=page.url, date=page.published, quote=claim.quote,
            ))
    for row in internal:
        if row["vendor_id"] != vendor.vendor_id or not _visible(row["access"], groups):
            continue  # hidden rows are not loaded, so they cannot leak into a verdict, a report or a trace
        source = f"policy://{row['doc_id']}"
        candidates.append(Fact(
            field=row["field"], value=row["value"], evidence="documented", source_id=source,
            url=source, date=date.fromisoformat(row["date"]), quote=row["quote"],
        ))
    best, merge_drops = merge(candidates)
    return flag_stale(best, as_of, max_age_days), drops + merge_drops
