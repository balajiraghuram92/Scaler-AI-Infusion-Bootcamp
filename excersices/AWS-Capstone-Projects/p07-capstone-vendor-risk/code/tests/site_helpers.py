"""Helpers for the site-brief tests. Fictional data only. Imports only app.site, so site tests collect on their own."""

from datetime import date

from app.site.data import load_corpus, load_pages, load_vendors
from app.site.types import Fact


def corpus():
    return load_corpus()


def page(page_id: str):
    return next(p for p in load_pages(corpus()) if p.page_id == page_id)


def vendor(vendor_id: str):
    return load_vendors(corpus())[vendor_id]


def fact(field: str, value: str, evidence: str = "documented", source: str = "ll-02",
         day: date = date(2026, 3, 15)) -> Fact:
    return Fact(field=field, value=value, evidence=evidence, source_id=source,
                url="https://example.test/page", date=day, quote="quoted text")


def facts_by_field(*items: Fact) -> dict[str, Fact]:
    return {f.field: f for f in items}
