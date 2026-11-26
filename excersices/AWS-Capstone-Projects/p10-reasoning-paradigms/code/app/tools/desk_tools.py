"""Two plain-Python tools over the fixture. Money maths stays in Python, never in model output."""

import json
from decimal import ROUND_HALF_UP, Decimal

from app.core.schemas import Company

_TWO_PLACES = Decimal("0.01")


def find_company(company_id: str, companies: list[Company]) -> Company:
    for company in companies:
        if company.company_id == company_id:
            return company
    known = ", ".join(company.company_id for company in companies)
    raise ValueError(f"unknown company_id {company_id!r}; known ids: {known}")


def surprise_decimal(company: Company) -> Decimal:
    """(actual - consensus) / |consensus| x 100, rounded half-up to two places."""
    if company.eps_consensus == 0:
        raise ValueError(f"consensus is zero for {company.company_id}; surprise is undefined")
    raw = (company.eps_actual - company.eps_consensus) / abs(company.eps_consensus) * 100
    return raw.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def surprise_pct(company_id: str, companies: list[Company]) -> str:
    return str(surprise_decimal(find_company(company_id, companies)))


def lookup_company(company_id: str, companies: list[Company]) -> str:
    company = find_company(company_id, companies)
    return json.dumps(
        {
            "company_id": company.company_id,
            "name": company.name,
            "eps_actual": str(company.eps_actual),
            "eps_consensus": str(company.eps_consensus),
            "guidance": company.guidance,
            "note": company.note,
        }
    )


TOOLS = {"lookup_company": lookup_company, "surprise_pct": surprise_pct}
