"""Per-analyst metric builders: CompanyFinancials in, named Decimals out. No LLM here.

A number that cannot be defended (zero denominator, negative CAGR start, missing market, peer or news data)
raises ValueError or MissingInputError. The analyst turns that into an error report.
Phase tags: P7 added the balance-sheet and dividend keys. P8 added the DCF and peer keys. P9 added news_lens.
P10 added the stress keys (risk.py).
"""

from decimal import Decimal

from app import quality, ratios, valuation  # later-phase modules are imported inside the functions that use them
from app.ratios import MONEY_PLACES, RATIO_PLACES, round_to
from app.schemas import CompanyFinancials, MissingInputError

# peer key (peers.WEIGHTS) -> the key our valuation metrics use for the same multiple
SUBJECT_KEYS = {
    "pe": "pe",
    "forward_pe": "forward_pe",
    "ev_ebitda": "ev_to_ebitda",
    "pb": "price_to_book",
    "ps": "price_to_sales",
}


def ratio_metrics(f: CompanyFinancials) -> dict[str, Decimal]:
    now, then = f.latest, f.first
    op_margin_now = ratios.divide(now.operating_income, now.revenue, "revenue")
    op_margin_then = ratios.divide(then.operating_income, then.revenue, "revenue")
    gross_margin = ratios.divide(now.revenue - now.cost_of_sales, now.revenue, "revenue")
    return {
        "gross_margin": round_to(gross_margin, RATIO_PLACES),
        "operating_margin": round_to(op_margin_now, RATIO_PLACES),
        "operating_margin_change": round_to(op_margin_now - op_margin_then, RATIO_PLACES),
        "net_margin": round_to(ratios.divide(now.net_income, now.revenue, "revenue"), RATIO_PLACES),
        "roe": round_to(ratios.divide(now.net_income, now.total_equity, "equity"), RATIO_PLACES),
        "roa": round_to(ratios.divide(now.net_income, now.total_assets, "total assets"), RATIO_PLACES),
        "current_ratio": round_to(
            ratios.divide(now.current_assets, now.current_liabilities, "current liabilities"), RATIO_PLACES
        ),
        "quick_ratio": round_to(
            ratios.divide(now.current_assets - now.inventory, now.current_liabilities, "current liabilities"),
            RATIO_PLACES,
        ),
    }


def growth_metrics(f: CompanyFinancials) -> dict[str, Decimal]:
    years = f.latest.fiscal_year - f.first.fiscal_year
    return {
        "revenue_cagr": round_to(
            ratios.cagr(f.first.revenue, f.latest.revenue, years), RATIO_PLACES
        ),
        "eps_cagr": round_to(
            ratios.cagr(f.first.eps_diluted, f.latest.eps_diluted, years), RATIO_PLACES
        ),
        "revenue_growth_latest_year": round_to(
            ratios.yoy_growth(f.previous.revenue, f.latest.revenue), RATIO_PLACES
        ),
    }


def valuation_metrics(f: CompanyFinancials) -> dict[str, Decimal]:
    if f.market is None:
        raise MissingInputError("market data (share price and shares outstanding) is missing")
    if f.peers is None:
        raise MissingInputError("peer multiples are missing")
    now, mkt = f.latest, f.market
    cap = valuation.market_cap(mkt.share_price, mkt.shares_outstanding)
    ev = valuation.enterprise_value(cap, now.total_debt, now.cash)
    ebitda = now.operating_income + now.depreciation_amortisation
    out = {
        "market_cap": round_to(cap, MONEY_PLACES),
        "enterprise_value": round_to(ev, MONEY_PLACES),
        "pe": valuation.multiple(mkt.share_price, now.eps_diluted, "EPS"),
        "ev_to_ebitda": valuation.multiple(ev, ebitda, "EBITDA"),
        "price_to_book": valuation.multiple(cap, now.total_equity, "equity"),
        "price_to_sales": valuation.multiple(cap, now.revenue, "revenue"),
        "ev_to_revenue": valuation.multiple(ev, now.revenue, "revenue"),
        "fcf_yield": round_to(valuation.fcf_yield(now.free_cash_flow, cap), RATIO_PLACES),
        "dividend_yield": round_to(ratios.divide(now.dividends_paid, cap, "market cap"), RATIO_PLACES),
        "payout_ratio": round_to(ratios.divide(now.dividends_paid, now.net_income, "net income"), RATIO_PLACES),
    }
    if mkt.eps_forward is not None:
        out["forward_pe"] = valuation.multiple(mkt.share_price, mkt.eps_forward, "forward EPS")
    out.update(_dcf_metrics(f))
    out["peer_premium_pct"] = _peer_premium(f.peers.as_dict(), out)
    return out


def _dcf_metrics(f: CompanyFinancials) -> dict[str, Decimal]:
    from app import dcf  # P8 module, imported here so P2 to P4 files collect without it

    scenario = dcf.scenarios(f)
    base = scenario["base"]
    return {
        "dcf_bear_per_share": scenario["bear"].per_share,
        "dcf_base_per_share": base.per_share,
        "dcf_bull_per_share": scenario["bull"].per_share,
        "dcf_upside_pct": dcf.upside_pct(base.per_share, f.market.share_price),  # type: ignore[union-attr]
        "terminal_share": round_to(base.terminal_share, RATIO_PLACES),
    }


def _peer_premium(peer_values: dict[str, Decimal], out: dict[str, Decimal]) -> Decimal:
    from app import peers  # P8 module

    subject = {
        peer_key: out[metric_key]
        for peer_key, metric_key in SUBJECT_KEYS.items()
        if metric_key in out and peer_key in peer_values
    }
    premium, _ = peers.weighted_premium(subject, peer_values)
    return premium


def risk_metrics(f: CompanyFinancials) -> dict[str, Decimal]:
    now = f.latest
    roe = ratios.divide(now.net_income, now.total_equity, "equity")
    debt_to_equity = ratios.divide(now.total_debt, now.total_equity, "equity")
    cover = ratios.interest_cover(now.operating_income, now.interest_expense)
    conversion = ratios.fcf_conversion(now.free_cash_flow, now.net_income)
    score = quality.quality_score(roe, debt_to_equity, cover, conversion)
    out = {
        "roe": round_to(roe, RATIO_PLACES),
        "debt_to_equity": round_to(debt_to_equity, RATIO_PLACES),
        "interest_cover": round_to(cover, RATIO_PLACES),
        "fcf_conversion": round_to(conversion, RATIO_PLACES),
        "quality_score": score,
    }
    from app import risk  # P10 module

    out.update(risk.stress_metrics(f))
    return out


def news_lens(f: CompanyFinancials) -> dict[str, Decimal]:
    """Added in P9. An empty news list raises ValueError, so the news analyst reports an error."""
    from app import news  # P9 module

    return news.summarise(f.news)
