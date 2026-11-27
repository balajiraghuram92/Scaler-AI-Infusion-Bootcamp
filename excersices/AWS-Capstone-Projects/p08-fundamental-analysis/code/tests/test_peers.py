"""P8 weighted peer premium: fixture golden value, missing multiples and refusals. Offline."""

import copy
from decimal import Decimal

import pytest

from app import metrics, peers
from app.schemas import CompanyFinancials, MissingInputError


def test_fixture_weighted_premium_uses_all_five_multiples(company_payload):
    # premiums: fwd 4.1875 (w 0.30), EV/EBITDA 16.6667 (0.25), P/E 21.2 (0.20), P/S 24.0 (0.15), P/B 36.5 (0.10)
    # sum = 16.9129, weights sum to 1.00, so the weighted premium is 16.9.
    f = CompanyFinancials.model_validate(company_payload)
    m = metrics.valuation_metrics(f)
    assert m["peer_premium_pct"] == Decimal("16.9")


def test_missing_forward_pe_drops_its_weight():
    subject = {"pe": Decimal("18.18"), "ev_ebitda": Decimal("10.50"), "pb": Decimal("2.73"), "ps": Decimal("2.48")}
    peer = {"pe": Decimal("15"), "ev_ebitda": Decimal("9"), "pb": Decimal("2"), "ps": Decimal("2")}
    value, breakdown = peers.weighted_premium(subject, peer)
    assert value == Decimal("22.4")  # (0.20 x 21.2 + 0.25 x 16.67 + 0.10 x 36.5 + 0.15 x 24) / 0.70
    assert "forward_pe" not in breakdown


def test_an_extreme_premium_is_capped_before_weighting():
    # P/B premium 242.7% is capped at 100%. P/E premium 0%. Weighted: (0.10 x 100 + 0.20 x 0) / 0.30 = 33.3.
    value, breakdown = peers.weighted_premium(
        {"pb": Decimal("6.854"), "pe": Decimal("15")}, {"pb": Decimal("2"), "pe": Decimal("15")}
    )
    assert value == Decimal("33.3")
    assert breakdown["pb"] == Decimal("242.7")  # the breakdown keeps the raw premium


def test_a_zero_peer_multiple_is_refused():
    with pytest.raises(ValueError, match="peer pe"):
        peers.weighted_premium({"pe": Decimal("10")}, {"pe": Decimal("0")})


def test_no_common_multiple_is_a_missing_input():
    with pytest.raises(MissingInputError):
        peers.weighted_premium({"pe": Decimal("10")}, {"ps": Decimal("2")})


def test_missing_peer_block_is_a_missing_input(company_payload):
    payload = copy.deepcopy(company_payload)
    del payload["peers"]
    with pytest.raises(MissingInputError, match="peer multiples"):
        metrics.valuation_metrics(CompanyFinancials.model_validate(payload))
