"""P9 news lens: headline scores, whole-word risk flags, the fixture aggregate and the confidence rule. Offline."""

from decimal import Decimal

import pytest

from app import news, stance
from app.schemas import CompanyFinancials, NewsItem


def items_from(payload: dict) -> list[NewsItem]:
    return CompanyFinancials.model_validate(payload).news


def test_redefines_is_not_a_fine():
    """Site bug (section 4.5): a substring test flags 'redefines' because it contains 'fine'."""
    title = "Kestrel redefines the premium components market"
    assert news.has_risk_keyword(title) is False
    assert news.score_headline(title) == Decimal("0.000")


def test_a_real_fine_is_a_risk_keyword():
    assert news.has_risk_keyword("Regulator fine of 5 million for late filing") is True


@pytest.mark.parametrize(
    "title, score",
    [
        ("Kestrel beats estimates as record orders surge", Decimal("1.000")),  # beats, record, surge
        ("Kestrel plant faces probe over supply delays", Decimal("-1.000")),  # probe
        ("Strong buyback offsets weak margins", Decimal("0.333")),  # 2 bullish, 1 bearish: (2 - 1) / 3
    ],
)
def test_headline_scores(title, score):
    assert news.score_headline(title) == score


def test_fixture_aggregate(company_payload):
    m = news.summarise(items_from(company_payload))
    assert m["avg_score"] == Decimal("0.000")  # (1 + 1 - 1 + 0 + 0 - 1) / 6
    assert m["article_count"] == Decimal(6)
    assert m["bullish_count"] == Decimal(2)
    assert m["bearish_count"] == Decimal(2)
    assert m["risk_flag_count"] == Decimal(1)  # the regulator fine headline only
    assert m["recent_count"] == Decimal(5)  # the 19 Nov headline is 31 days before the newest
    assert news.sentiment_label(m["avg_score"]) == "NEUTRAL"
    assert news.sentiment_confidence(6, 5) == "MEDIUM"


def test_fixture_themes(company_payload):
    bullish, bearish = news.themes(items_from(company_payload))
    assert bullish == ["beats", "record", "strong", "surge", "upgrade"]
    assert bearish == ["fine", "probe"]


def test_empty_news_is_refused():
    with pytest.raises(ValueError, match="no news"):
        news.summarise([])


def test_the_headline_count_is_clamped():
    assert news.clamp_limit(0) == 1
    assert news.clamp_limit(7) == 7
    assert news.clamp_limit(50) == 20


@pytest.mark.parametrize("count, recent, expected", [(4, 4, "LOW"), (6, 5, "MEDIUM"), (12, 8, "HIGH")])
def test_sentiment_confidence_rule(count, recent, expected):
    assert news.sentiment_confidence(count, recent) == expected


@pytest.mark.parametrize(
    "average, label",
    [(Decimal("0.5"), "STRONGLY BULLISH"), (Decimal("0.2"), "BULLISH"), (Decimal("0"), "NEUTRAL"),
     (Decimal("-0.2"), "BEARISH"), (Decimal("-0.5"), "STRONGLY BEARISH")],
)
def test_sentiment_label_bands(average, label):
    assert news.sentiment_label(average) == label


def test_sentiment_stance_reads_the_average():
    assert stance.sentiment_stance({"avg_score": Decimal("0.2")}) == stance.POSITIVE
    assert stance.sentiment_stance({"avg_score": Decimal("-0.2")}) == stance.NEGATIVE
    assert stance.sentiment_stance({"avg_score": Decimal("0.1")}) == stance.NEUTRAL
