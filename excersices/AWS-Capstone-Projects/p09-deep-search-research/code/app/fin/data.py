"""Tool parsers, offline: raw API payloads become clean forms. The live HTTP calls are in live.py.
Field names follow the site's sample. Print one raw response on the first live run (code/README.md)."""
import re
from decimal import ROUND_HALF_UP, Decimal

from app.fin.models import CompanyMetrics
from app.fin.ratios import growth_pct, pct, pe_ratio, to_millions

ITEM_1A_RE = re.compile(r"item\s*1a\.?\s*[-:—]?\s*risk\s+factors", re.IGNORECASE)
ITEM_1B_RE = re.compile(r"item\s*1b\b", re.IGNORECASE)
CELL_RE = re.compile(r"^(\()?\s*\$?\s*(\d[\d,]*(?:\.\d+)?)\s*(\))?\s*(billion|million|thousand|[BbMmKk])?$")
FOOTNOTE_SUFFIX_RE = re.compile(r"^(.*\S)\s*\(\d{1,2}\)$")  # an amount with a marker after it, such as '24,631 (1)'
UNIT_TO_MILLIONS = {  # the table's unit (or the cell's own suffix) as a factor to $ millions
    "b": Decimal(1000), "billion": Decimal(1000),
    "m": Decimal(1), "million": Decimal(1),
    "k": Decimal("0.001"), "thousand": Decimal("0.001"),
}


def _dec(value) -> Decimal | None:
    if value is None or value == "":
        return None
    return Decimal(str(value))


def parse_amount(cell: str, table_unit: str = "million", accounting_row: bool = False) -> Decimal:
    """A filing table cell to $ millions. Reads '$89,394', '(1,234)' as negative, '1.2B' and '1,234,500 thousand'.

    Decision (28 Nov, documented in DESIGN 14.5 item 5): a BARE parenthesised number, with no '$', no comma,
    no decimal point and no unit word, such as '(12)', is read as POSITIVE 12, because a table cannot tell a
    footnote marker from a small negative. It is read as negative only when the caller says the row is an
    accounting row (accounting_row=True). A marker after an amount, as in '24,631 (1)', is dropped first."""
    text = cell.strip()
    marked = FOOTNOTE_SUFFIX_RE.match(text)
    if marked:
        text = marked.group(1)
    match = CELL_RE.match(text)
    if not match or bool(match.group(1)) != bool(match.group(3)):
        raise ValueError(f"not an amount: {text!r}")
    open_paren, digits, _close, suffix = match.groups()
    value = Decimal(digits.replace(",", ""))
    bare = bool(open_paren) and not suffix and "$" not in text and "," not in digits and "." not in digits
    negative = bool(open_paren) and (not bare or accounting_row)
    factor = UNIT_TO_MILLIONS.get((suffix or table_unit).lower())
    if factor is None:
        raise ValueError(f"unknown unit {(suffix or table_unit)!r}")
    result = (value * factor).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return -result if negative else result


def parse_metrics(ticker: str, income_payload: dict, snapshot_payload: dict) -> CompanyMetrics:
    """Newest annual statement first. Growth needs the prior year. P/E needs positive EPS. Missing fields stay None."""
    statements = income_payload.get("income_statements") or []
    if not statements:
        raise ValueError(f"no income statements returned for {ticker}")
    latest = statements[0]
    prior = statements[1] if len(statements) > 1 else {}
    snapshot = snapshot_payload.get("snapshot") or {}
    revenue = _dec(latest.get("revenue"))
    eps = _dec(latest.get("earnings_per_share"))
    price = _dec(snapshot.get("price") or snapshot.get("close"))
    period_end = str(latest.get("period_end") or "")  # for example "2024-01-28"; the month gives the year end
    return CompanyMetrics(
        ticker=ticker.upper(),
        fiscal_year=int(latest["fiscal_year"]),
        year_end_month=int(period_end[5:7]),
        revenue=to_millions(revenue),
        revenue_growth=growth_pct(revenue, _dec(prior.get("revenue"))),
        eps=eps,
        gross_margin=pct(_dec(latest.get("gross_profit")), revenue),
        operating_margin=pct(_dec(latest.get("operating_income")), revenue),
        pe_ratio=pe_ratio(price, eps),
        market_cap=to_millions(_dec(snapshot.get("market_cap"))),
    )


def trim_risk_section(filing_text: str, max_chars: int = 6000) -> str:
    """Item 1A (Risk Factors) of a 10-K, read from the longest match. The table of contents has an Item 1A line
    followed at once by Item 1B, so it is the shortest match and loses."""
    best = ""
    for start in ITEM_1A_RE.finditer(filing_text):
        end = ITEM_1B_RE.search(filing_text, start.end())
        section = filing_text[start.start() : end.start() if end else len(filing_text)]
        if len(section) > len(best):
            best = section
    if not best:
        raise ValueError("Item 1A (Risk Factors) was not found in the filing")
    return " ".join(best.split())[:max_chars]


def format_news(payload: dict) -> str:
    """Search results to one text block: title and link, then the summary. Results without a link or text are skipped."""
    rows = []
    for item in payload.get("results") or []:
        url = str(item.get("url") or "").strip()
        content = str(item.get("content") or "").strip()
        if url and content:
            rows.append(f"{item.get('title') or 'Untitled'} ({url})\n{content}")
    return "\n\n".join(rows)


def edgar_user_agent(email: str | None) -> str:
    """SEC EDGAR asks for a contact address in the User-Agent header. Fails fast when it is missing."""
    address = (email or "").strip()
    if not address:
        raise ValueError("SEC_EDGAR_EMAIL is missing: SEC EDGAR asks for a contact email in the User-Agent header.")
    return f"deep-search-research/0.1 ({address})"
