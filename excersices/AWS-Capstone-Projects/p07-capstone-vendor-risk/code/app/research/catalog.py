"""Plain-data config for the vendor checks: the check list, the trusted domains and the 24-month window.

The checks and the trusted domains are JSON files next to this module. Edit the data, not the code.
"""

from __future__ import annotations

import calendar
import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, Field

from app.schemas import Vendor

RESEARCH_DIR = Path(__file__).resolve().parent
CHECKS_PATH = RESEARCH_DIR / "checks.json"
TRUSTED_PATH = RESEARCH_DIR / "trusted_domains.json"


class CheckDef(BaseModel):
    """One fixed question about the vendor. supports and contradicts are exact phrases, matched case-sensitively."""

    check_id: str = Field(pattern=r"^[a-z][a-z_]*$")
    question: str = Field(min_length=1)
    search_terms: str = Field(min_length=1)
    supports: list[str] = Field(min_length=1)  # a verbatim phrase here supports the good answer
    contradicts: list[str] = Field(min_length=1)  # a verbatim phrase here reports the bad answer


class TrustedDomains(BaseModel):
    note: str = ""
    domains: list[str] = Field(min_length=1)


@lru_cache(maxsize=4)
def load_checks(path: Path = CHECKS_PATH) -> tuple[CheckDef, ...]:
    """The fixed checks. The brief asks for three or four, with unique ids."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    checks = tuple(CheckDef.model_validate(row) for row in rows)
    if not 3 <= len(checks) <= 4:
        raise ValueError(f"the check catalog must hold 3 or 4 checks, found {len(checks)}")
    ids = [check.check_id for check in checks]
    if len(set(ids)) != len(ids):
        raise ValueError("check ids must be unique")
    return checks


@lru_cache(maxsize=4)
def load_trusted_domains(path: Path = TRUSTED_PATH) -> frozenset[str]:
    config = TrustedDomains.model_validate_json(path.read_text(encoding="utf-8"))
    return frozenset(domain.strip().lower() for domain in config.domains)


def is_trusted_url(url: str, trusted: frozenset[str]) -> bool:
    """True when the URL is http(s) and its host is a trusted domain or a subdomain of one."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        return False
    host = (parts.hostname or "").lower()
    return any(host == domain or host.endswith("." + domain) for domain in trusted)


def check_query(vendor: Vendor, spec: CheckDef) -> str:
    """The search query for one check. Tests and fixtures build their stub keys with this same function."""
    return f"{vendor.name} {spec.search_terms}"


def months_before(day: date, months: int) -> date:
    """The same day, a number of months earlier. A day that does not exist then moves to the month's last day."""
    index = day.year * 12 + (day.month - 1) - months
    year, month0 = divmod(index, 12)
    month = month0 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last_day))
