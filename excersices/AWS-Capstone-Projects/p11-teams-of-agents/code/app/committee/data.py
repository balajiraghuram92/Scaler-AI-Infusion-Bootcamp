"""Load the fictional company and case fixtures. Paths are arguments; nothing is hard-coded here."""

import json
from pathlib import Path

from app.committee.schemas import Company, CommitteeCase


def load_companies(path: Path) -> dict[str, Company]:
    rows = json.loads(path.read_text(encoding="utf-8"))["companies"]
    companies = [Company.model_validate(row) for row in rows]
    return {company.company_id: company for company in companies}


def load_cases(path: Path) -> list[CommitteeCase]:
    rows = json.loads(path.read_text(encoding="utf-8"))["cases"]
    return [CommitteeCase.model_validate(row) for row in rows]
