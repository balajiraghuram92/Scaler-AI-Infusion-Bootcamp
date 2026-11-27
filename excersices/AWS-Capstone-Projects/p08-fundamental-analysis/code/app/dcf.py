"""DCF: five explicit years of free cash flow, then a Gordon terminal value. Pure Decimal maths, no LLM (ADR-003).

Baseline 8% growth, 9% discount, 3% terminal (site section 4.4). choose_inputs may move them only by the
rules below, and each move carries the reason. Bull and bear cases move growth and discount together.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.ratios import MONEY_PLACES, PERCENT_PLACES, RATIO_PLACES, cagr, divide, round_to, yoy_growth
from app.schemas import CompanyFinancials, MissingInputError

BASE_GROWTH = Decimal("0.08")
BASE_DISCOUNT = Decimal("0.09")
BASE_TERMINAL = Decimal("0.03")
MAX_TERMINAL = Decimal("0.03")  # never above 3%: the terminal value divides by (discount - terminal)
CAGR_GAP = Decimal("0.03")  # move growth only when the FCF CAGR is more than 3 points from 8%
GROWTH_FLOOR = Decimal("0.06")
GROWTH_CAP = Decimal("0.12")  # our cap: one strong year cannot push growth above 12%
SHRINKING_GROWTH = Decimal("0.03")  # our value when revenue fell in both latest years
LEVERAGE_TRIGGER = Decimal("3.0")  # debt / equity above 3.0x with falling FCF raises the discount rate
RAISED_DISCOUNT = Decimal("0.10")  # lower end of the site's 10 to 12% range
GROWTH_STEP = Decimal("0.02")  # bull and bear: plus or minus 2 points on growth
DISCOUNT_STEP = Decimal("0.01")  # bull and bear: minus or plus 1 point on discount
YEARS = 5


@dataclass(frozen=True)
class DcfInputs:
    growth: Decimal
    discount: Decimal
    terminal: Decimal
    reasons: tuple[str, ...]  # one line per input: "baseline" or the data point that moved it


@dataclass(frozen=True)
class DcfResult:
    per_share: Decimal  # rounded to cents, USD per share
    enterprise_value: Decimal  # USD millions
    terminal_share: Decimal  # share of enterprise value from years 6 onward (site: about three-quarters)


def _pct(value: Decimal) -> str:
    return f"{value * 100:.1f}%"


def _revenue_fell_twice(f: CompanyFinancials) -> bool:
    revenue = [y.revenue for y in f.years]
    return yoy_growth(revenue[-3], revenue[-2]) < 0 and yoy_growth(revenue[-2], revenue[-1]) < 0


def _growth(f: CompanyFinancials, fcf_cagr: Decimal) -> tuple[Decimal, str]:
    if len(f.years) >= 3 and _revenue_fell_twice(f):
        return SHRINKING_GROWTH, f"growth {_pct(SHRINKING_GROWTH)}: revenue fell in both latest years"
    if abs(fcf_cagr - BASE_GROWTH) > CAGR_GAP:
        moved = min(max(fcf_cagr, GROWTH_FLOOR), GROWTH_CAP)
        return moved, (
            f"growth {_pct(moved)}: FCF CAGR {_pct(fcf_cagr)} is more than 3 points from 8%, "
            "kept between 6% and 12%"
        )
    return BASE_GROWTH, f"growth {_pct(BASE_GROWTH)}: baseline, no adjustment triggered"


def _discount(f: CompanyFinancials) -> tuple[Decimal, str]:
    debt_to_equity = divide(f.latest.total_debt, f.latest.total_equity, "equity")
    fcf_falling = f.latest.free_cash_flow < f.previous.free_cash_flow
    if debt_to_equity > LEVERAGE_TRIGGER and fcf_falling:
        return RAISED_DISCOUNT, (
            f"discount {_pct(RAISED_DISCOUNT)}: debt/equity {debt_to_equity:.2f} is above 3.0 and FCF fell"
        )
    return BASE_DISCOUNT, f"discount {_pct(BASE_DISCOUNT)}: baseline, no adjustment triggered"


def choose_inputs(f: CompanyFinancials) -> DcfInputs:
    """Rule-based DCF inputs. The same company always gets the same inputs and the same reasons."""
    fcf_cagr = cagr(f.first.free_cash_flow, f.latest.free_cash_flow, f.latest.fiscal_year - f.first.fiscal_year)
    growth, growth_reason = _growth(f, round_to(fcf_cagr, RATIO_PLACES))
    discount, discount_reason = _discount(f)
    terminal_reason = f"terminal {_pct(BASE_TERMINAL)}: baseline for a stable company, never above 3%"
    return DcfInputs(growth, discount, BASE_TERMINAL, (growth_reason, discount_reason, terminal_reason))


def dcf_value(
    fcf: Decimal, net_debt: Decimal, shares: Decimal, growth: Decimal, discount: Decimal, terminal: Decimal
) -> DcfResult:
    if terminal > MAX_TERMINAL:
        raise ValueError(f"terminal growth {terminal} is above the 3% cap")
    if discount <= terminal:
        raise ValueError("discount rate must be above terminal growth")
    if shares <= 0:
        raise ValueError("shares outstanding must be positive")
    flow, pv_explicit = fcf, Decimal(0)
    for year in range(1, YEARS + 1):
        flow = flow * (1 + growth)
        pv_explicit += flow / (1 + discount) ** year
    pv_terminal = flow * (1 + terminal) / (discount - terminal) / (1 + discount) ** YEARS
    enterprise = pv_explicit + pv_terminal
    per_share = round_to((enterprise - net_debt) / shares, MONEY_PLACES)
    return DcfResult(per_share, enterprise, divide(pv_terminal, enterprise, "enterprise value"))


def scenarios(f: CompanyFinancials) -> dict[str, DcfResult]:
    """Bear, base and bull values. Bull is faster growth and a lower discount rate."""
    if f.market is None:
        raise MissingInputError("market data (share price and shares outstanding) is missing")
    base = choose_inputs(f)
    fcf = f.latest.free_cash_flow
    net_debt = f.latest.total_debt - f.latest.cash
    shares = f.market.shares_outstanding
    cases = {
        "bear": (base.growth - GROWTH_STEP, base.discount + DISCOUNT_STEP),
        "base": (base.growth, base.discount),
        "bull": (base.growth + GROWTH_STEP, base.discount - DISCOUNT_STEP),
    }
    return {name: dcf_value(fcf, net_debt, shares, g, d, base.terminal) for name, (g, d) in cases.items()}


def upside_pct(intrinsic: Decimal, price: Decimal) -> Decimal:
    """Positive means the price is below the intrinsic value (cheap). Mirror image of a peer premium."""
    return round_to((divide(intrinsic, price, "share price") - 1) * 100, PERCENT_PLACES)
