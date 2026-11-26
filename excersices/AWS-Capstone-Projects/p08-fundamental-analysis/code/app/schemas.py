"""Input contracts. Money is Decimal and arrives as JSON strings (never floats). Units: USD millions."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, Field, model_validator


def _refuse_json_number(value: Any) -> Any:
    """json.loads turns a bare number into a float before Decimal sees it, so refuse it: send a string."""
    if isinstance(value, float):
        raise ValueError('a decimal must be a JSON string such as "1210.00", not a number')
    return value


DecimalStr = Annotated[Decimal, BeforeValidator(_refuse_json_number)]


class MissingInputError(ValueError):
    """A metric needs an input that is absent, so the analyst reports an error instead of guessing."""


class YearStatement(BaseModel):
    fiscal_year: int = Field(ge=1990, le=2100)
    revenue: DecimalStr
    cost_of_sales: DecimalStr
    operating_income: DecimalStr  # EBIT
    depreciation_amortisation: DecimalStr
    interest_expense: DecimalStr = Field(ge=0)
    net_income: DecimalStr
    eps_diluted: DecimalStr
    total_equity: DecimalStr
    total_debt: DecimalStr = Field(ge=0)
    cash: DecimalStr = Field(ge=0)
    free_cash_flow: DecimalStr


class MarketData(BaseModel):
    as_of: date
    share_price: DecimalStr = Field(gt=0)
    shares_outstanding: DecimalStr = Field(gt=0)  # millions


class CompanyFinancials(BaseModel):
    ticker: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=1, max_length=120)
    currency: str = "USD"
    data_note: str = "FICTIONAL company and figures for teaching"
    years: list[YearStatement] = Field(min_length=2)
    market: MarketData | None = None

    @model_validator(mode="after")
    def years_must_be_unique_and_ascending(self) -> "CompanyFinancials":
        years = [y.fiscal_year for y in self.years]
        if years != sorted(set(years)):
            raise ValueError("fiscal years must be unique and in ascending order")
        return self

    @property
    def first(self) -> YearStatement:
        return self.years[0]

    @property
    def previous(self) -> YearStatement:
        return self.years[-2]

    @property
    def latest(self) -> YearStatement:
        return self.years[-1]
