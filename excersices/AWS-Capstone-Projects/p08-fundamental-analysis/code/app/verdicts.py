"""Labels and the rating table (added in P10). Every label is a rule on numbers. The LLM never sets one (ADR-003).

Valuation scale: SIGNIFICANTLY UNDERVALUED (rank -2) ... SIGNIFICANTLY OVERVALUED (rank +2). Positive rank = expensive.
Both the DCF label and the peer label live on this one scale, so their ranks can be compared directly.
"""

from decimal import Decimal

from app.news import sentiment_label
from app.reports import AnalystReport

VALUATION_SCALE = (
    "SIGNIFICANTLY UNDERVALUED",
    "SLIGHTLY UNDERVALUED",
    "FAIRLY VALUED",
    "SLIGHTLY OVERVALUED",
    "SIGNIFICANTLY OVERVALUED",
)
RISK_COLUMNS = ("LOW", "MODERATE", "ELEVATED", "HIGH")
RATING_TABLE: dict[str, tuple[str, str, str, str]] = {  # valuation label -> rating per risk column
    "SIGNIFICANTLY UNDERVALUED": ("STRONG BUY", "BUY", "HOLD", "HOLD"),
    "SLIGHTLY UNDERVALUED": ("BUY", "BUY", "HOLD", "HOLD"),
    "FAIRLY VALUED": ("HOLD", "HOLD", "HOLD", "HOLD"),
    "SLIGHTLY OVERVALUED": ("HOLD", "SELL", "SELL", "STRONG SELL"),
    "SIGNIFICANTLY OVERVALUED": ("HOLD", "SELL", "STRONG SELL", "STRONG SELL"),
}
LABEL_KEYS = ("valuation_verdict", "valuation_confidence", "risk_verdict", "financial_health", "sentiment_verdict")
ROLE_RATIO, ROLE_GROWTH = "ratio_analyst", "growth_analyst"
ROLE_VALUATION, ROLE_RISK, ROLE_NEWS = "valuation_analyst", "risk_quality_analyst", "news_sentiment_analyst"


def dcf_verdict(upside: Decimal) -> str:
    """DCF upside is (intrinsic / price - 1). Positive means cheap, so the label is on the undervalued side."""
    if upside > 30:
        return VALUATION_SCALE[0]
    if upside > 15:
        return VALUATION_SCALE[1]
    if upside >= -15:
        return VALUATION_SCALE[2]
    if upside >= -30:
        return VALUATION_SCALE[3]
    return VALUATION_SCALE[4]


def peer_verdict(premium: Decimal) -> str:
    """Peer premium is (company / peers - 1). Positive means expensive, so the label is on the overvalued side."""
    if premium > 30:
        return VALUATION_SCALE[4]
    if premium > 15:
        return VALUATION_SCALE[3]
    if premium >= -15:
        return VALUATION_SCALE[2]
    if premium >= -30:
        return VALUATION_SCALE[1]
    return VALUATION_SCALE[0]


def rank(label: str) -> int:
    return VALUATION_SCALE.index(label) - 2


def combine_valuation(dcf_label: str, peer_label: str) -> tuple[str, str]:
    """Return (combined label, confidence). The more cautious (more expensive) reading wins when they differ.

    HIGH: same label. MEDIUM: one level apart. LOW: two or more levels apart, or opposite directions.
    """
    gap = abs(rank(dcf_label) - rank(peer_label))
    confidence = "HIGH" if gap == 0 else "MEDIUM" if gap == 1 else "LOW"
    return VALUATION_SCALE[max(rank(dcf_label), rank(peer_label)) + 2], confidence


def risk_verdict(debt_to_equity: Decimal, quality_score: Decimal) -> str:
    """Returns the bare column name used by RATING_TABLE: LOW, MODERATE, ELEVATED or HIGH."""
    if debt_to_equity >= Decimal("1.5") or quality_score < Decimal("40"):
        return "HIGH"
    if debt_to_equity >= Decimal("1.0") or quality_score < Decimal("50"):
        return "ELEVATED"
    if debt_to_equity > Decimal("0.5") or quality_score < Decimal("60"):
        return "MODERATE"
    return "LOW"


def financial_health(stances: list[str]) -> str:
    """From the ratio, growth and risk stances. STRONG: all positive. WEAK: two or more negative.
    SOLID: no negative and at least one positive. Anything else is MIXED."""
    positives, negatives = stances.count("positive"), stances.count("negative")
    if positives == len(stances):
        return "STRONG"
    if negatives >= 2:
        return "WEAK"
    if negatives == 0 and positives >= 1:
        return "SOLID"
    return "MIXED"


def rating_for(valuation: str, risk: str) -> str:
    return RATING_TABLE[valuation][RISK_COLUMNS.index(risk)]


def rating_from(labels: dict[str, str | None], complete: bool) -> str | None:
    """A rating is issued only for a complete view, so a partial view never looks like a full one."""
    if not complete or labels["valuation_verdict"] is None or labels["risk_verdict"] is None:
        return None
    return rating_for(labels["valuation_verdict"], labels["risk_verdict"])


def labels_from_reports(by_role: dict[str, AnalystReport]) -> dict[str, str | None]:
    """Only ok reports should be passed in. Missing lenses leave their labels as None."""
    out: dict[str, str | None] = dict.fromkeys(LABEL_KEYS)
    valuation = by_role.get(ROLE_VALUATION)
    if valuation is not None:
        out["valuation_verdict"], out["valuation_confidence"] = combine_valuation(
            dcf_verdict(valuation.metrics["dcf_upside_pct"]),
            peer_verdict(valuation.metrics["peer_premium_pct"]),
        )
    risk = by_role.get(ROLE_RISK)
    if risk is not None:
        out["risk_verdict"] = risk_verdict(risk.metrics["debt_to_equity"], risk.metrics["quality_score"])
    health_inputs = [by_role[role] for role in (ROLE_RATIO, ROLE_GROWTH, ROLE_RISK) if role in by_role]
    if len(health_inputs) == 3:
        out["financial_health"] = financial_health([report.stance or "neutral" for report in health_inputs])
    news = by_role.get(ROLE_NEWS)
    if news is not None:
        out["sentiment_verdict"] = sentiment_label(news.metrics["avg_score"])
    return out
