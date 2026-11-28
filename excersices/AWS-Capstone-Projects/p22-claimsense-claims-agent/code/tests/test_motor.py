"""Line-by-line depreciation, deductible, IDV cap and total loss. Worked numbers are the site's (solution, section 7.3).

The DEP-1 metal bands are a FICTIONAL test table, except the one point the site shows: 38 months gives 25% for metal.
"""

from decimal import Decimal

from app.domain.motor import assess_claim, assess_lines, deductible_for, metal_rate

TABLE = {
    "plastic_rubber": "50",
    "fibre_glass": "30",   # fictional
    "glass": "0",          # fictional
    "labour": "0",
    "metal_by_age_months": [["12", "10"], ["24", "15"], ["36", "20"], ["48", "25"], ["600", "40"]],  # fictional bands
}
CLM_1001_LINES = [
    {"description": "Front bumper", "category": "plastic_rubber", "amount": "6500.00"},
    {"description": "Left headlamp assembly", "category": "plastic_rubber", "amount": "8200.00"},
    {"description": "Front bumper bracket", "category": "metal", "amount": "1200.00"},
    {"description": "Labour and painting", "category": "labour", "amount": "4800.00"},
]


def test_clm_1001_lines_match_the_site_worked_example() -> None:
    lines = assess_lines(CLM_1001_LINES, age_months=38, table=TABLE, zero_dep=False)
    assert [str(line.depreciation) for line in lines] == ["3250.00", "4100.00", "300.00", "0.00"]
    assert lines[2].rate == Decimal("25")  # 38 months -> metal 25%, the site's figure


def test_clm_1001_payable_is_exactly_12050() -> None:
    lines = assess_lines(CLM_1001_LINES, age_months=38, table=TABLE, zero_dep=False)
    result = assess_claim(lines, engine_cc=1200, idv=Decimal("500000"))
    assert result["gross"] == Decimal("20700.00")
    assert result["depreciation"] == Decimal("7650.00")
    assert result["deductible"] == Decimal("1000")
    assert result["payable"] == Decimal("12050.00")
    assert result["total_loss"] is False


def test_zero_dep_removes_depreciation_on_parts() -> None:
    lines = assess_lines(CLM_1001_LINES, age_months=38, table=TABLE, zero_dep=True)
    assert sum(line.depreciation for line in lines) == Decimal("0.00")


def test_clm_1010_is_a_total_loss_paid_at_idv_minus_deductible() -> None:
    # Site: gross Rs.2,13,000 is above 75% of IDV Rs.2,40,000 (180,000), so payable is 2,39,000.
    items = [{"description": "Whole car", "category": "labour", "amount": "213000.00"}]
    lines = assess_lines(items, age_months=60, table=TABLE, zero_dep=False)
    result = assess_claim(lines, engine_cc=1200, idv=Decimal("240000"))
    assert result["total_loss"] is True
    assert result["payable"] == Decimal("239000.00")


def test_payable_is_capped_at_idv() -> None:
    items = [{"description": "Labour only", "category": "labour", "amount": "10000.00"}]
    lines = assess_lines(items, age_months=0, table=TABLE, zero_dep=False)
    result = assess_claim(lines, engine_cc=1200, idv=Decimal("9500"))  # 10000 is above 75% of 9500 -> total loss
    assert result["total_loss"] is True
    assert result["payable"] == Decimal("8500.00")


def test_deductible_by_engine_size() -> None:
    assert deductible_for(1500) == Decimal("1000")
    assert deductible_for(1501) == Decimal("2000")


def test_metal_band_uses_first_band_that_covers_the_age() -> None:
    bands = TABLE["metal_by_age_months"]
    assert metal_rate(38, bands) == Decimal("25")
    assert metal_rate(12, bands) == Decimal("10")
    assert metal_rate(700, bands) == Decimal("40")
