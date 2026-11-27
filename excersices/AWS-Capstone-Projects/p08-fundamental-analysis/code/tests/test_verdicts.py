"""P10 labels and the rating table: band edges, the mirror trap, confidence, all 20 table cells. Offline."""

from decimal import Decimal

import pytest

from app import verdicts
from app.reports import AnalystReport

D = Decimal
FAIR, SLIGHT_UNDER, SIG_UNDER = "FAIRLY VALUED", "SLIGHTLY UNDERVALUED", "SIGNIFICANTLY UNDERVALUED"
SLIGHT_OVER, SIG_OVER = "SLIGHTLY OVERVALUED", "SIGNIFICANTLY OVERVALUED"


@pytest.mark.parametrize(
    "upside, label",
    [(D("31"), SIG_UNDER), (D("30"), SLIGHT_UNDER), (D("15"), FAIR), (D("-15"), FAIR),
     (D("-16"), SLIGHT_OVER), (D("-30"), SLIGHT_OVER), (D("-31"), SIG_OVER)],
)
def test_dcf_label_bands(upside, label):
    assert verdicts.dcf_verdict(upside) == label


@pytest.mark.parametrize(
    "premium, label",
    [(D("31"), SIG_OVER), (D("16"), SLIGHT_OVER), (D("0"), FAIR), (D("-20"), SLIGHT_UNDER), (D("-31"), SIG_UNDER)],
)
def test_peer_label_bands(premium, label):
    assert verdicts.peer_verdict(premium) == label


def test_mirror_trap_opposite_directions_give_low_confidence():
    """Cheap by DCF (+40% upside) and expensive by peers (+40% premium) are opposite readings of the same scale."""
    dcf_label, peer_label = verdicts.dcf_verdict(D("40")), verdicts.peer_verdict(D("40"))
    assert (dcf_label, peer_label) == (SIG_UNDER, SIG_OVER)
    assert verdicts.combine_valuation(dcf_label, peer_label) == (SIG_OVER, "LOW")


def test_same_label_is_high_confidence():
    assert verdicts.combine_valuation(FAIR, FAIR) == (FAIR, "HIGH")


def test_one_level_apart_is_medium_and_takes_the_cautious_label():
    assert verdicts.combine_valuation(FAIR, SLIGHT_OVER) == (SLIGHT_OVER, "MEDIUM")


def test_fixture_combination(company_payload):
    # DCF upside 3.1 is FAIRLY VALUED; peer premium 16.9 is SLIGHTLY OVERVALUED. One level apart: MEDIUM.
    assert verdicts.combine_valuation(verdicts.dcf_verdict(D("3.1")), verdicts.peer_verdict(D("16.9"))) == (
        SLIGHT_OVER,
        "MEDIUM",
    )


TABLE_CASES = [
    (SIG_UNDER, "LOW", "STRONG BUY"), (SIG_UNDER, "MODERATE", "BUY"), (SIG_UNDER, "ELEVATED", "HOLD"), (SIG_UNDER, "HIGH", "HOLD"),
    (SLIGHT_UNDER, "LOW", "BUY"), (SLIGHT_UNDER, "MODERATE", "BUY"), (SLIGHT_UNDER, "ELEVATED", "HOLD"), (SLIGHT_UNDER, "HIGH", "HOLD"),
    (FAIR, "LOW", "HOLD"), (FAIR, "MODERATE", "HOLD"), (FAIR, "ELEVATED", "HOLD"), (FAIR, "HIGH", "HOLD"),
    (SLIGHT_OVER, "LOW", "HOLD"), (SLIGHT_OVER, "MODERATE", "SELL"), (SLIGHT_OVER, "ELEVATED", "SELL"), (SLIGHT_OVER, "HIGH", "STRONG SELL"),
    (SIG_OVER, "LOW", "HOLD"), (SIG_OVER, "MODERATE", "SELL"), (SIG_OVER, "ELEVATED", "STRONG SELL"), (SIG_OVER, "HIGH", "STRONG SELL"),
]


@pytest.mark.parametrize("valuation, risk, rating", TABLE_CASES)
def test_rating_table_matches_the_site(valuation, risk, rating):
    assert verdicts.rating_for(valuation, risk) == rating


def test_site_example_and_fixture_rating():
    assert verdicts.rating_for(SLIGHT_UNDER, "LOW") == "BUY"  # the site's worked example
    assert verdicts.rating_for(SLIGHT_OVER, "LOW") == "HOLD"  # the fixture


def test_rating_is_issued_only_for_a_complete_view():
    labels = {"valuation_verdict": SLIGHT_OVER, "risk_verdict": "LOW"}
    assert verdicts.rating_from(labels, complete=False) is None
    assert verdicts.rating_from(labels, complete=True) == "HOLD"


@pytest.mark.parametrize(
    "de, quality, label",
    [(D("0.33"), D("84.4"), "LOW"), (D("0.8"), D("70"), "MODERATE"), (D("1.2"), D("70"), "ELEVATED"),
     (D("0.2"), D("35"), "HIGH"), (D("1.6"), D("90"), "HIGH")],
)
def test_risk_verdict_bands(de, quality, label):
    assert verdicts.risk_verdict(de, quality) == label


@pytest.mark.parametrize(
    "stances, label",
    [(["positive", "positive", "positive"], "STRONG"), (["positive", "neutral", "neutral"], "SOLID"),
     (["positive", "neutral", "negative"], "MIXED"), (["negative", "negative", "positive"], "WEAK"),
     (["neutral", "neutral", "neutral"], "MIXED")],
)
def test_financial_health_rule(stances, label):
    assert verdicts.financial_health(stances) == label


def report(role, metrics=None, stance="positive"):
    return AnalystReport(role=role, title=role, status="ok", stance=stance, metrics=metrics or {})


def test_labels_from_reports_for_the_fixture():
    by_role = {
        "valuation_analyst": report(
            "valuation_analyst", {"dcf_upside_pct": D("3.1"), "peer_premium_pct": D("16.9")}, "neutral"
        ),
        "risk_quality_analyst": report(
            "risk_quality_analyst", {"debt_to_equity": D("0.3273"), "quality_score": D("84.4")}
        ),
        "ratio_analyst": report("ratio_analyst"),
        "growth_analyst": report("growth_analyst"),
        "news_sentiment_analyst": report("news_sentiment_analyst", {"avg_score": D("0.000")}, "neutral"),
    }
    labels = verdicts.labels_from_reports(by_role)
    assert labels == {
        "valuation_verdict": SLIGHT_OVER,
        "valuation_confidence": "MEDIUM",
        "risk_verdict": "LOW",
        "financial_health": "STRONG",
        "sentiment_verdict": "NEUTRAL",
    }


def test_missing_lenses_leave_their_labels_empty():
    labels = verdicts.labels_from_reports({"ratio_analyst": report("ratio_analyst")})
    assert all(value is None for value in labels.values())
