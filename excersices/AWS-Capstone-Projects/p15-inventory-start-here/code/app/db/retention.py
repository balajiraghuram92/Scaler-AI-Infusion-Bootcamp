"""chat_log retention (DESIGN open question 10, closed 27 Nov). Deletes chat turns older than N days.

Run from code/: RETENTION_DATABASE_URL=... python -m app.db.retention --days 30
It must use the retention role from scripts/least_privilege.sql. The app role has no DELETE, so only this job can remove rows.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import Delete, delete
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import load_env, require_env
from app.db.models import ChatLog
from app.db.session import make_engine, make_session_factory

DEFAULT_DAYS = 30


def retention_cutoff(now: datetime, days: int) -> datetime:
    if days < 1:
        raise ValueError("retention days must be at least 1")
    return now - timedelta(days=days)


def purge_statement(cutoff: datetime) -> Delete:
    return delete(ChatLog).where(ChatLog.created_at < cutoff)


def purge_chat_log(session_factory: sessionmaker[Session], days: int, now: datetime | None = None) -> int:
    cutoff = retention_cutoff(now or datetime.now(timezone.utc), days)
    with session_factory.begin() as session:
        result = session.execute(purge_statement(cutoff))
        return int(result.rowcount or 0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Delete chat_log rows older than N days.")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    args = parser.parse_args(argv)
    load_env()
    engine = make_engine(require_env("RETENTION_DATABASE_URL"))
    deleted = purge_chat_log(make_session_factory(engine), args.days)
    engine.dispose()
    print(f"Deleted {deleted} chat_log rows older than {args.days} days")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
