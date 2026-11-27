"""Phase 0 budget tests: the Budget dataclass and expired(). Imports only app.budget, so this file collects in Phase 0.
The run-level budget tests (search cap, wall clock, in-flight overrun) are in test_budget_run.py."""
import pytest

from app.budget import Budget, expired


def test_budget_rejects_zero_limits():
    with pytest.raises(ValueError):
        Budget(max_searches=0)
    with pytest.raises(ValueError):
        Budget(max_pages=0)
    with pytest.raises(ValueError):
        Budget(timeout_s=0)


def test_expired_is_true_exactly_at_the_limit():
    assert expired(started_at=10.0, now=70.0, timeout_s=60.0) is True
    assert expired(started_at=10.0, now=69.9, timeout_s=60.0) is False
