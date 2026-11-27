"""CRITIC's number check, on the site's Coca-Cola briefing numbers (6.5). Decimal, relative tolerance."""

import json
from decimal import Decimal
from pathlib import Path

from app.core.numbers_check import verify_numbers

SITE = Path(__file__).resolve().parent / "fixtures" / "site_worked_examples.json"
TOLERANCE_STRICT = Decimal("0.0005")  # 0.05 percent, the site's strict setting
TOLERANCE_LOOSE = Decimal("0.005")  # 0.5 percent, the site's loose setting


def _briefing() -> tuple[dict, dict]:
    raw = json.loads(SITE.read_text(encoding="utf-8"))["critic_briefing"]
    claims = {k: Decimal(v) for k, v in raw["draft"].items()}
    sources = {k: Decimal(v) for k, v in raw["sources"].items()}
    return claims, sources


def test_three_wrong_numbers_are_all_reported() -> None:
    claims, sources = _briefing()
    assert verify_numbers(claims, sources, TOLERANCE_STRICT) == [
        "open_price: draft says 78.29, source says 78.37",
        "ttm_revenue_bn: draft says 45.0, source says 46.0",
        "dividend_ps: draft says 1.80, source says 1.84",
    ]


def test_a_loose_tolerance_lets_the_small_price_slip_through() -> None:
    claims, sources = _briefing()
    issues = verify_numbers(claims, sources, TOLERANCE_LOOSE)
    assert not any(issue.startswith("open_price") for issue in issues)  # 0.10 percent is inside 0.5 percent
    assert any(issue.startswith("ttm_revenue_bn") for issue in issues)  # a one-billion gap is not


def test_correct_numbers_are_clean() -> None:
    _, sources = _briefing()
    assert verify_numbers(dict(sources), sources) == []


def test_a_missing_claim_is_an_issue() -> None:
    _, sources = _briefing()
    issues = verify_numbers({"open_price": sources["open_price"]}, sources)
    assert "ttm_revenue_bn: missing from the draft (source says 46.0)" in issues


def test_tolerance_is_relative_not_a_fixed_gap() -> None:
    # 0.08 is a big gap on a 2.00 stock and a tiny one on a 1000.00 stock.
    assert verify_numbers({"x": Decimal("2.00")}, {"x": Decimal("2.08")}) != []
    assert verify_numbers({"x": Decimal("1000.00")}, {"x": Decimal("1000.08")}) == []
