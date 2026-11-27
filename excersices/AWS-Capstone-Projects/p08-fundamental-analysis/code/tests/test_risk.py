"""P10 stress test and risk register: golden values from the fixture and the burning-cash rule. Offline."""

from decimal import Decimal

from app import metrics, risk
from app.schemas import CompanyFinancials


def load(payload: dict) -> CompanyFinancials:
    return CompanyFinancials.model_validate(payload)


def test_stress_test_golden(company_payload):
    s = risk.stress_metrics(load(company_payload))
    assert s["stressed_operating_income"] == Decimal("145.20")  # 242 - 0.20 x 1210 x 0.40
    assert s["stressed_interest_cover"] == Decimal("6.6000")  # 145.2 / 22
    assert s["cash_runway_months"] == Decimal("2.3554")  # 190 / (968 / 12)


def test_register_severities_for_the_fixture(company_payload):
    m = {**metrics.risk_metrics(load(company_payload)), "risk_flag_count": Decimal(1)}
    rows = risk.register(m)
    assert [row[2] for row in rows] == ["LOW", "LOW", "LOW", "MEDIUM"]
    assert rows[2][0] == "Cash runway (not burning cash)"  # FCF conversion is positive


def test_runway_matters_only_when_cash_is_burned(company_payload):
    m = {**metrics.risk_metrics(load(company_payload)), "risk_flag_count": Decimal(0)}
    m["fcf_conversion"] = Decimal("-0.5")  # burning cash
    m["cash_runway_months"] = Decimal("2")
    assert risk.register(m)[2][2] == "HIGH"
