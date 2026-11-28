"""Trim environment: the site's hand-checked example (8 percent on two names gives 33.6 percent and 21 bps), and copies."""

from decimal import Decimal

from app.lats.trim_env import apply_trim, initial_state, reached_target


def test_the_site_example_by_hand() -> None:
    child, observation = apply_trim(initial_state(), ["NVDA", "MSFT"], Decimal("8.0"))
    assert child.tech_exposure_pct == Decimal("33.6")  # 40 minus 8 x 2 x 0.4
    assert child.slippage_bps == [Decimal("21.0")]  # 5 + 2 x 2 + 8 x 1.5
    assert "Slippage 21.0 bps" in observation


def test_the_parent_state_is_never_changed() -> None:
    parent = initial_state()
    apply_trim(parent, ["NVDA"], Decimal("5.0"))
    assert parent.tech_exposure_pct == Decimal("40.0")
    assert parent.slippage_bps == []


def test_target_is_reached_at_or_below_thirty() -> None:
    assert reached_target(initial_state()) is False
    at_target = initial_state().model_copy(update={"tech_exposure_pct": Decimal("30.0")})
    assert reached_target(at_target) is True
