"""Loads the FICTIONAL data pack from code/data/. Plain files in, typed models out. Nothing here decides a verdict."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from app.site.types import Page, SiteRequirement, SiteVendor

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
AS_OF = date(2026, 11, 27)  # the site's data pack date; passed explicitly everywhere, never read from the clock
SITE_USER = "nimbu-mart"  # owner of the policy corpus (policy chunks need a user_id)


def load_requirements(path: Path = DATA_DIR / "requirements.yaml") -> list[SiteRequirement]:
    rows = yaml.safe_load(path.read_text(encoding="utf-8"))["requirements"]
    reqs = [SiteRequirement.model_validate(row) for row in rows]
    if len({r.clause for r in reqs}) != len(reqs):
        raise ValueError("requirement clauses must be unique")
    return reqs


def load_corpus(path: Path = DATA_DIR / "vendor_web" / "corpus.json") -> dict[str, Any]:
    """Raw corpus: vendors, pages, internal_facts. Pages and vendors are validated by the callers below."""
    return json.loads(path.read_text(encoding="utf-8"))


def load_vendors(corpus: dict[str, Any]) -> dict[str, SiteVendor]:
    return {row["vendor_id"]: SiteVendor.model_validate(row) for row in corpus["vendors"]}


def load_pages(corpus: dict[str, Any]) -> list[Page]:
    pages = [Page.model_validate(row) for row in corpus["pages"]]
    if len({p.page_id for p in pages}) != len(pages):
        raise ValueError("page ids must be unique")
    return pages


def load_internal_facts(corpus: dict[str, Any]) -> list[dict[str, Any]]:
    """Facts from restricted documents. Each row names the groups that may see it (access)."""
    return list(corpus["internal_facts"])


def load_gold(path: Path = DATA_DIR / "gold_set.json") -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_red_team(path: Path = DATA_DIR / "red_team.json") -> list[dict[str, Any]]:
    return list(json.loads(path.read_text(encoding="utf-8"))["attacks"])
