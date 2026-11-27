"""chat_log retention tests (offline). No database: the cutoff maths and the compiled DELETE are checked.

The live delete runs under the retention role (scripts/least_privilege.sql) and is not tested here.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.dialects import postgresql

NOW = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)


def test_cutoff_is_the_given_number_of_days_before_now():
    from app.db.retention import retention_cutoff

    assert retention_cutoff(NOW, 30) == NOW - timedelta(days=30)


def test_cutoff_refuses_fewer_than_one_day():
    from app.db.retention import retention_cutoff

    with pytest.raises(ValueError, match="at least 1"):
        retention_cutoff(NOW, 0)


def test_the_delete_removes_only_chat_rows_older_than_the_cutoff():
    from app.db.retention import purge_statement, retention_cutoff

    compiled = purge_statement(retention_cutoff(NOW, 30)).compile(dialect=postgresql.dialect())

    assert str(compiled).startswith("DELETE FROM chat_log WHERE chat_log.created_at < ")
    assert list(compiled.params.values()) == [NOW - timedelta(days=30)]  # the bound value is the cutoff
