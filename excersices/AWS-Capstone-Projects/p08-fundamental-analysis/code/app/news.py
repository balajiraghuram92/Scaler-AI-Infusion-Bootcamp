"""News and sentiment (site section 4.5). Offline: headlines come from the company payload.

Keyword scores are crude on purpose. The lens reads the aggregate, and the risk headlines go to the reader.
Matching is by whole word. A substring test would flag "redefines" as containing "fine" (site bug, fixed here).
"""

import re
from datetime import date
from decimal import Decimal

from app.ratios import round_to
from app.schemas import NewsItem

BULLISH_SIGNALS = frozenset({
    "beat", "beats", "record", "surge", "upgrade", "growth", "strong",
    "raises", "buyback", "outperform", "jumps", "rally", "gains", "boosts",
})
BEARISH_SIGNALS = frozenset({
    "miss", "misses", "fall", "falls", "drop", "decline", "cut", "downgrade",
    "lawsuit", "probe", "investigation", "antitrust", "recall", "fine", "fined", "weak", "loss",
})
RISK_KEYWORDS = frozenset({
    "fraud", "investigation", "antitrust", "lawsuit", "recall", "scandal", "penalty", "fine", "fined",
})
LIMIT_DEFAULT = 15  # headlines the lens reads, newest first
LIMIT_MIN, LIMIT_MAX = 1, 20
RECENT_DAYS = 30
SCORE_PLACES = Decimal("0.001")
LEAN = Decimal("0.15")  # a headline or an average must lean past this to count as bullish or bearish
_WORD = re.compile(r"[a-z]+")


def words(text: str) -> list[str]:
    """Lower-case words only, so 'redefines' is one word and never matches 'fine'."""
    return _WORD.findall(text.lower())


def score_headline(text: str) -> Decimal:
    """(bullish words - bearish words) / (bullish + bearish), between -1 and +1. No signal words gives 0."""
    tokens = words(text)
    bull = sum(1 for word in tokens if word in BULLISH_SIGNALS)
    bear = sum(1 for word in tokens if word in BEARISH_SIGNALS)
    if bull + bear == 0:
        return Decimal("0.000")
    return round_to(Decimal(bull - bear) / Decimal(bull + bear), SCORE_PLACES)


def headline_lean(score: Decimal) -> str:
    if score > LEAN:
        return "bullish"
    if score < -LEAN:
        return "bearish"
    return "neutral"


def has_risk_keyword(title: str) -> bool:
    return any(word in RISK_KEYWORDS for word in words(title))


def clamp_limit(requested: int) -> int:
    """The number of headlines is kept between 1 and 20, whatever the caller asks for."""
    return max(LIMIT_MIN, min(requested, LIMIT_MAX))


def sentiment_label(average: Decimal) -> str:
    if average > Decimal("0.40"):
        return "STRONGLY BULLISH"
    if average > LEAN:
        return "BULLISH"
    if average < Decimal("-0.40"):
        return "STRONGLY BEARISH"
    if average < -LEAN:
        return "BEARISH"
    return "NEUTRAL"


def sentiment_confidence(count: int, recent: int) -> str:
    """Our rule: LOW under 5 articles; HIGH with 10 or more articles, 7 or more of them recent."""
    if count < 5:
        return "LOW"
    if count >= 10 and recent >= 7:
        return "HIGH"
    return "MEDIUM"


def themes(items: list[NewsItem]) -> tuple[list[str], list[str]]:
    """Signal words found in any headline, sorted, at most five each: (bullish themes, bearish themes)."""
    found = {word for item in items for word in words(item.title)}
    bullish = [word for word in sorted(BULLISH_SIGNALS) if word in found][:5]
    bearish = [word for word in sorted(BEARISH_SIGNALS) if word in found][:5]
    return bullish, bearish


def summarise(items: list[NewsItem]) -> dict[str, Decimal]:
    """Metrics for the news lens. Raises ValueError when there is nothing to read (the analyst reports it)."""
    if not items:
        raise ValueError("no news articles were supplied")
    ordered = sorted(items, key=lambda item: item.published_at, reverse=True)[: clamp_limit(LIMIT_DEFAULT)]
    scores = [score_headline(item.title) for item in ordered]
    newest: date = ordered[0].published_at
    recent = sum(1 for item in ordered if (newest - item.published_at).days <= RECENT_DAYS)
    leans = [headline_lean(score) for score in scores]
    return {
        "avg_score": round_to(sum(scores, Decimal(0)) / len(scores), SCORE_PLACES),
        "article_count": Decimal(len(ordered)),
        "bullish_count": Decimal(leans.count("bullish")),
        "bearish_count": Decimal(leans.count("bearish")),
        "risk_flag_count": Decimal(sum(1 for item in ordered if has_risk_keyword(item.title))),
        "recent_count": Decimal(recent),
    }
