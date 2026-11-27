"""The site's auto worked example, with invented data: payout 3800.00 and fraud score 0; the suspicious variant scores 60."""

import json
from decimal import Decimal

from app.claims.auto_example import auto_fraud_score, auto_payout
from helpers import FIXTURES

FIX = json.loads((FIXTURES / "auto_claim.json").read_text(encoding="utf-8"))


def test_the_worked_example_pays_3800():
    claim = FIX["claim"]
    payout = auto_payout(claim["repair_items"], Decimal(claim["deductible"]), Decimal(claim["limit"]))
    assert str(payout) == FIX["expected"]["payout"] == "3800.00"


def test_the_payout_is_capped_and_never_negative():
    assert auto_payout([{"item": "x", "cost": "80000.00"}], Decimal("500.00"), Decimal("50000.00")) == Decimal("50000.00")
    assert auto_payout([{"item": "x", "cost": "100.00"}], Decimal("500.00"), Decimal("50000.00")) == Decimal("0")


def test_the_clean_claim_scores_zero():
    c = FIX["claim"]
    clean = auto_fraud_score(c["inception_date"], c["loss_date"], c["prior_claims_12m"], c["reported_date"])
    assert clean["fraud_score"] == FIX["expected"]["fraud_score"]
    assert clean["fraud_recommendation"] == "proceed"


def test_the_suspicious_variant_scores_60_and_goes_to_investigation():
    c, sus = FIX["claim"], FIX["suspicious"]
    flagged = auto_fraud_score(sus["inception_date"], c["loss_date"], sus["prior_claims_12m"], sus["reported_date"])
    assert flagged["fraud_score"] == sus["expected"]["fraud_score"] == 60
    assert flagged["fraud_recommendation"] == "investigate"
    assert len(flagged["red_flags"]) == 3
