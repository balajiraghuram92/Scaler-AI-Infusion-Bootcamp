"""Clock helper. Database datetimes are naive UTC, so services receive a naive UTC `now`."""

from __future__ import annotations

from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
