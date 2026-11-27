"""Money maths in integer minor units, settings fail-fast, and the payment stub's key check."""

from __future__ import annotations

import pytest

from app.core.config import load_settings
from app.core.money import minimum_next_bid, require_positive_minor


def test_minimum_next_bid_is_exact():
    assert minimum_next_bid(100_000, 10_000, has_bids=False) == 100_000
    assert minimum_next_bid(100_000, 10_000, has_bids=True) == 110_000


def test_one_paisa_increments_do_not_drift():
    current = 100
    for _ in range(1_000):
        current = minimum_next_bid(current, 1, has_bids=True)
    assert current == 1_100


def test_require_positive_minor_rejects_floats_bools_and_strings():
    for bad in (0, -5, 10.5, True, "100"):
        with pytest.raises(ValueError):
            require_positive_minor(bad)  # type: ignore[arg-type]
    assert require_positive_minor(1) == 1


def test_load_settings_requires_database_url():
    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_settings({})


def test_load_settings_defaults_and_rejects_bad_increment():
    settings = load_settings({"DATABASE_URL": "sqlite:///x.db"})
    assert settings.currency == "INR"
    assert settings.min_bid_increment_minor == 100
    with pytest.raises(ValueError, match="integer"):
        load_settings({"DATABASE_URL": "sqlite:///x.db", "MIN_BID_INCREMENT_MINOR": "ten"})


def test_payment_stub_requires_key():
    from app.adapters.payments import StripeStylePayments  # Phase 6 module, imported here

    with pytest.raises(ValueError, match="PAYMENT_API_KEY"):
        StripeStylePayments(None)
