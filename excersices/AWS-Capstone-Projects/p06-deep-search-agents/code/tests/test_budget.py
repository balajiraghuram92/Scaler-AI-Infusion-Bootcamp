"""P0. Budget limits are plain Python: bad limits fail at construction, and the quotas never add up to more than the total."""
import pytest

from app.budget import MAX_CHECKS, MAX_ROUNDS, Budget, expired, page_quota, token_quota


def test_default_budget_is_valid():
    budget = Budget()
    assert budget.max_rounds == 2
    assert budget.max_searches == 10


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_searches": 0},
        {"max_searches": MAX_CHECKS * MAX_ROUNDS + 1},
        {"max_pages": 0},
        {"timeout_s": 0.0},
        {"max_tokens": 0},
        {"max_rounds": 0},
        {"max_rounds": MAX_ROUNDS + 1},
    ],
)
def test_zero_or_oversized_limits_are_rejected(kwargs):
    with pytest.raises(ValueError):
        Budget(**kwargs)


def test_quotas_never_exceed_the_total():
    for workers in range(1, 11):
        assert page_quota(40, workers) * workers <= 40
        assert token_quota(200_000, workers) * workers <= 200_000


def test_zero_workers_is_rejected():
    with pytest.raises(ValueError):
        page_quota(40, 0)


def test_expired_compares_two_readings_from_the_same_clock():
    assert expired(started_at=10.0, now=70.0, timeout_s=60.0)
    assert not expired(started_at=10.0, now=69.9, timeout_s=60.0)
