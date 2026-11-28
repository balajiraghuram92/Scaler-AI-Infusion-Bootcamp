"""Drift maths on synthetic samples. The KS test at D = 0 is the regression case: it must give p = 1, not 0."""
import pytest

from app.eval.drift_stats import ks_2samp, mann_whitney, psi, psi_level, psi_noise_floor

EDGES = [20, 35, 50, 70, 90]


def test_psi_of_identical_samples_is_zero():
    sample = [10] * 250 + [80] * 250
    assert psi(sample, list(sample), EDGES) == pytest.approx(0.0, abs=1e-12)


def test_psi_flags_a_moved_population_as_act():
    baseline = [10] * 250 + [80] * 250  # half in bucket 0, half in bucket 4
    current = [80] * 500  # everything moved to bucket 4
    value = psi(baseline, current, EDGES)
    assert value > 0.25
    assert psi_level(value) == "ACT"


def test_noise_floor_for_500_against_500_in_six_buckets_is_0_02():
    assert psi_noise_floor(500, 500, 6) == pytest.approx(0.02)


@pytest.mark.parametrize("value, level", [(0.05, "stable"), (0.10, "WATCH"), (0.25, "ACT")])
def test_psi_level_boundaries(value, level):
    assert psi_level(value) == level


def test_ks_of_identical_samples_is_d_zero_and_p_one():
    sample = list(range(50))
    d, p = ks_2samp(sample, list(sample))
    assert d == 0.0
    assert p == pytest.approx(1.0)


def test_ks_of_separated_samples_is_d_one_and_p_tiny():
    d, p = ks_2samp(list(range(100)), list(range(100, 200)))
    assert d == 1.0
    assert p < 1e-6


def test_mann_whitney_of_identical_samples_is_centred_on_no_shift():
    sample = list(range(50))
    u, p = mann_whitney(sample, list(sample))
    assert u == pytest.approx(1250.0)  # n1 * n2 / 2
    assert p == pytest.approx(1.0)


def test_mann_whitney_of_separated_samples_is_significant():
    u, p = mann_whitney(list(range(100)), list(range(100, 200)))
    assert u == 0.0
    assert p < 1e-6
