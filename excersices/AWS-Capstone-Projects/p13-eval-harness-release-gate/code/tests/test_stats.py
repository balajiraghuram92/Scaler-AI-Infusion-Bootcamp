"""Statistics by hand: each expected value below is worked out on paper in the comment, not copied from a run."""
import pytest

from app.eval.stats import (
    bootstrap_kappa_ci,
    chi_square_2x2,
    cohen_kappa,
    disparate_impact,
    p99,
    wilson_ci,
)


def test_wilson_interval_for_290_of_300_is_about_94_to_98_percent():
    low, high = wilson_ci(290, 300)
    assert low == pytest.approx(0.940, abs=0.001)  # centre 0.9608 minus half-width 0.0210
    assert high == pytest.approx(0.982, abs=0.001)  # centre 0.9608 plus half-width 0.0210


def test_wilson_interval_stays_inside_zero_and_one():
    assert wilson_ci(0, 20)[0] == pytest.approx(0.0, abs=1e-12)
    low, high = wilson_ci(300, 300)
    assert high == 1.0 and 0.98 < low < 1.0
    assert wilson_ci(0, 0) == (0.0, 1.0)


def test_identical_groups_have_no_chi_square_signal():
    chi2, p = chi_square_2x2(30, 60, 30, 60)
    assert chi2 == pytest.approx(0.0, abs=1e-12)
    assert p == pytest.approx(1.0)


def test_a_large_gap_in_approve_rates_is_significant():
    # 80 of 100 against 50 of 100. Expected cells 65, 35, 65, 35. Four terms of 225/65 or 225/35 sum to 19.78.
    chi2, p = chi_square_2x2(80, 100, 50, 100)
    assert chi2 == pytest.approx(19.78, abs=0.01)
    assert p < 0.001


def test_disparate_impact_is_the_lower_rate_over_the_higher():
    ratio, p = disparate_impact(4, 6, 1, 6)  # (1/6) / (4/6)
    assert ratio == pytest.approx(0.25)
    assert 0.0 < p < 1.0


def test_disparate_impact_with_no_approvals_in_either_group_is_no_disparity():
    assert disparate_impact(0, 6, 0, 6)[0] == 1.0


def test_disparate_impact_needs_both_groups():
    with pytest.raises(ValueError, match="each group"):
        disparate_impact(1, 0, 1, 2)


def test_p99_is_the_nearest_rank_value():
    assert p99([float(i) for i in range(1, 101)]) == 99.0  # rank ceil(0.99 * 100) = 99
    assert p99([7.5]) == 7.5


def test_p99_refuses_an_empty_list():
    with pytest.raises(ValueError):
        p99([])


def test_kappa_is_one_for_identical_labels():
    labels = ["good", "bad", "good", "good"]
    assert cohen_kappa(labels, labels) == 1.0


def test_an_always_yes_judge_has_kappa_zero_despite_80_percent_agreement():
    # Observed 0.8. Chance: 0.8 * 1.0 + 0.2 * 0.0 = 0.8. Kappa = (0.8 - 0.8) / 0.2 = 0.
    human = ["grounded"] * 48 + ["ungrounded"] * 12
    judge = ["grounded"] * 60
    assert cohen_kappa(human, judge) == pytest.approx(0.0, abs=1e-12)


def test_kappa_refuses_lists_of_different_lengths():
    with pytest.raises(ValueError):
        cohen_kappa(["good"], ["good", "bad"])


def test_bootstrap_interval_collapses_to_one_when_the_labels_agree_everywhere():
    labels = ["good", "bad"] * 10
    assert bootstrap_kappa_ci(labels, labels, n_boot=200) == (1.0, 1.0)
