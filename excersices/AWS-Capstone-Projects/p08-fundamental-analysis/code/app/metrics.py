"""Per-analyst metric builders: CompanyFinancials in, named Decimals out. No LLM here.

A number that cannot be defended (zero denominator, negative CAGR start, missing market data)
raises ValueError or MissingInputError. The analyst turns that into an error report.
"""

from decimal import Decimal

from app import quality, ratios, valuation
from app.ratios import MONEY_PLACES, RATIO_PLACES, round_to
from app.schemas import CompanyFinancials, MissingInputError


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
    now, mkt = f.latest, f.market
    cap = valuation.market_cap(mkt.share_price, mkt.shares_outstanding)
    ev = valuation.enterprise_value(cap, now.total_debt, now.cash)
    ebitda = now.operating_income + now.depreciation_amortisation
    return {
        "market_cap": round_to(cap, MONEY_PLACES),
        "enterprise_value": round_to(ev, MONEY_PLACES),
        "pe": valuation.multiple(mkt.share_price, now.eps_diluted, "EPS"),
        "ev_to_ebitda": valuation.multiple(ev, ebitda, "EBITDA"),
        "price_to_book": valuation.multiple(cap, now.total_equity, "equity"),
        "price_to_sales": valuation.multiple(cap, now.revenue, "revenue"),
        "fcf_yield": round_to(valuation.fcf_yield(now.free_cash_flow, cap), RATIO_PLACES),
    }


def risk_metrics(f: CompanyFinancials) -> dict[str, Decimal]:
    now = f.latest
    roe = ratios.divide(now.net_income, now.total_equity, "equity")
    debt_to_equity = ratios.divide(now.total_debt, now.total_equity, "equity")
    cover = ratios.interest_cover(now.operating_income, now.interest_expense)
    conversion = ratios.fcf_conversion(now.free_cash_flow, now.net_income)
    score = quality.quality_score(roe, debt_to_equity, cover, conversion)
    return {
        "roe": round_to(roe, RATIO_PLACES),
        "debt_to_equity": round_to(debt_to_equity, RATIO_PLACES),
        "interest_cover": round_to(cover, RATIO_PLACES),
        "fcf_conversion": round_to(conversion, RATIO_PLACES),
        "quality_score": score,
    }
