"""Text brief (added in P11). The site's fixed layout (section 4.7) filled in by code. The LLM supplies the thesis only.

Every verdict, the rating derivation, the DCF inputs with their reasons, the risk register and the source list
come from Python, so an auditor can check the brief line by line.
"""

from decimal import Decimal

from app import dcf, news
from app.reports import NOT_ADVICE, PortfolioView
from app.risk import register
from app.schemas import CompanyFinancials


def _metric(view: PortfolioView, role: str) -> dict[str, Decimal]:
    for report in view.reports:
        if report.role == role and report.status == "ok":
            return report.metrics
    return {}


def _risk_table(view: PortfolioView) -> list[str]:
    risk = _metric(view, "risk_quality_analyst")
    if not risk:
        return ["  n/a (risk lens did not complete)"]
    news_metrics = _metric(view, "news_sentiment_analyst")
    merged = {**risk, "risk_flag_count": news_metrics.get("risk_flag_count", Decimal(0))}
    rows = ["  Risk | Category | Severity | Evidence"]
    rows += [f"  {name} | {cat} | {sev} | {evidence}" for name, cat, sev, evidence in register(merged)]
    return rows


def _valuation_inputs(financials: CompanyFinancials | None) -> list[str]:
    if financials is None or financials.market is None:
        return ["  n/a (no market data)"]
    inputs = dcf.choose_inputs(financials)
    return [f"  DCF input: {reason}" for reason in inputs.reasons]


def _news_lines(financials: CompanyFinancials | None) -> list[str]:
    if financials is None or not financials.news:
        return ["  none supplied"]
    bullish, bearish = news.themes(financials.news)
    flagged = [item.title for item in financials.news if news.has_risk_keyword(item.title)]
    return [
        f"  Bullish themes: {', '.join(bullish) or 'none'}",
        f"  Bearish themes: {', '.join(bearish) or 'none'}",
        f"  Risk headlines: {'; '.join(flagged) or 'none'}",
    ]


def _sources(financials: CompanyFinancials | None) -> list[str]:
    if financials is None or not financials.news:
        return ["  none supplied"]
    return [
        f"  [{number}] {item.title} -- {item.publisher} ({item.published_at}) | "
        f"{news.headline_lean(news.score_headline(item.title))} | {item.url or 'no link'}"
        for number, item in enumerate(financials.news, start=1)
    ]


def render_brief(view: PortfolioView, financials: CompanyFinancials | None) -> str:
    valuation = _metric(view, "valuation_analyst")
    price = financials.market.share_price if financials and financials.market else None
    lines = [
        "FUNDAMENTAL ANALYSIS BRIEF",
        f"{view.company} ({view.ticker})",
        "",
        "INVESTMENT VERDICT",
        f"  Valuation verdict: {view.valuation_verdict or 'n/a'} (confidence {view.valuation_confidence or 'n/a'})",
        f"  Risk verdict: {view.risk_verdict or 'n/a'}",
        f"  Applying rating table => {view.rating or 'not issued (view incomplete)'}",
        f"Overall Rating: {view.rating or 'not issued'}",
        f"Sentiment: {view.sentiment_verdict or 'n/a'} | Financial health: {view.financial_health or 'n/a'}",
    ]
    if valuation:
        lines.append(
            f"Intrinsic value (DCF, base): {valuation['dcf_base_per_share']} per share "
            f"(bear {valuation['dcf_bear_per_share']}, bull {valuation['dcf_bull_per_share']})"
        )
    if price is not None:
        lines.append(f"Current price: {price}; upside/downside: {valuation.get('dcf_upside_pct', 'n/a')}%")
    lines += ["", "VALUATION ANALYSIS", *_valuation_inputs(financials)]
    if valuation:
        lines.append(f"  Peer premium (weighted, capped per multiple): {valuation['peer_premium_pct']}%")
    lines += ["", "RISK REGISTER", *_risk_table(view)]
    lines += ["", "MARKET SENTIMENT", *_news_lines(financials)]
    lines += ["", "THESIS"]
    if view.thesis:
        lines.append(f"  {view.thesis}")
        lines += [f"  - {point}" for point in view.what_would_change_our_mind]
    else:
        lines.append(f"  (not written: {view.pm_error or 'no analyst reports'})")
    lines += ["", "RAW NEWS SOURCES", *_sources(financials), "", NOT_ADVICE]
    return "\n".join(lines)
