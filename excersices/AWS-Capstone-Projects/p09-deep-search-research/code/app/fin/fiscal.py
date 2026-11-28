"""Fiscal calendar: which calendar months a company's fiscal year and quarters cover. Plain Python.

A fiscal year is named by the calendar year in which it ends. NVIDIA ends in late January, so FY2024 runs
from February 2023 to January 2024, and most of it falls in calendar 2023."""
from collections import Counter

MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _month_at(year: int, month: int, offset: int) -> tuple[int, int]:
    total = year * 12 + (month - 1) + offset
    return total // 12, total % 12 + 1


def _check_month(year_end_month: int) -> None:
    if not 1 <= year_end_month <= 12:
        raise ValueError(f"year_end_month must be 1 to 12, got {year_end_month}")


def fiscal_year_months(year_end_month: int, fiscal_year: int) -> list[tuple[int, int]]:
    """The twelve (calendar year, month) pairs of a fiscal year, oldest first."""
    _check_month(year_end_month)
    return [_month_at(fiscal_year, year_end_month, offset) for offset in range(-11, 1)]


def fiscal_quarter_months(year_end_month: int, fiscal_year: int, quarter: int) -> list[tuple[int, int]]:
    """The three (calendar year, month) pairs of fiscal quarter 1 to 4."""
    if quarter not in (1, 2, 3, 4):
        raise ValueError(f"quarter must be 1 to 4, got {quarter}")
    months = fiscal_year_months(year_end_month, fiscal_year)
    return months[(quarter - 1) * 3 : quarter * 3]


def calendar_label(year_end_month: int, fiscal_year: int, quarter: int) -> str:
    """'CY2024 Q1' when the quarter's three months sit in one calendar quarter. Otherwise the month range and the
    number of calendar quarters it spans, so nobody compares it silently with a calendar quarter."""
    months = fiscal_quarter_months(year_end_month, fiscal_year, quarter)
    quarters: list[tuple[int, int]] = []
    for year, month in months:
        key = (year, (month - 1) // 3 + 1)
        if key not in quarters:
            quarters.append(key)
    if len(quarters) == 1:
        year, number = quarters[0]
        return f"CY{year} Q{number}"
    (first_year, first_month), (last_year, last_month) = months[0], months[-1]
    return (
        f"{MONTH_NAMES[first_month - 1]} {first_year} to {MONTH_NAMES[last_month - 1]} {last_year} "
        f"(spans {len(quarters)} calendar quarters)"
    )


def dominant_calendar_year(year_end_month: int, fiscal_year: int) -> int:
    """The calendar year that holds most of the fiscal year's months. A tie goes to the later year."""
    counts = Counter(year for year, _ in fiscal_year_months(year_end_month, fiscal_year))
    return max(counts, key=lambda year: (counts[year], year))
