"""Audit trail persistence for investment_committee: PostgreSQL in live app, InMemory fake in tests."""

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Protocol

from sqlalchemy import DateTime, Engine, String, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class CommitteeDecisionRow(Base):
    __tablename__ = "committee_decisions"

    decision_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    thread_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    case_id: Mapped[str] = mapped_column(String(64), nullable=False)
    company_id: Mapped[str] = mapped_column(String(32), nullable=False)
    final_decision: Mapped[str] = mapped_column(String(32), nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    inputs_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    record_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    audit_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


def create_schema(engine: Engine) -> None:
    Base.metadata.create_all(engine)


def canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class CommitteeStore(Protocol):
    def save_decision(
        self,
        *,
        user_id: str,
        thread_id: str,
        record: dict[str, Any],
    ) -> str: ...

    def list_decisions(self, user_id: str) -> list[dict[str, Any]]: ...


class InMemoryCommitteeStore:
    """In-memory audit store fake for offline unit tests (zero SQLite)."""

    def __init__(self) -> None:
        self.decisions: list[dict[str, Any]] = []

    def save_decision(self, *, user_id: str, thread_id: str, record: dict[str, Any]) -> str:
        decision_id = str(record.get("decision_id") or uuid.uuid4().hex)
        self.decisions.append({**record, "decision_id": decision_id, "user_id": user_id, "thread_id": thread_id})
        return decision_id

    def list_decisions(self, user_id: str) -> list[dict[str, Any]]:
        return [d for d in self.decisions if d["user_id"] == user_id]


class PostgresCommitteeStore:
    """PostgreSQL audit trail store filtered strictly by authenticated user_id."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def save_decision(self, *, user_id: str, thread_id: str, record: dict[str, Any]) -> str:
        decision_id = str(record.get("decision_id") or uuid.uuid4().hex)
        with self._sessions() as session:
            row = CommitteeDecisionRow(
                decision_id=decision_id,
                user_id=user_id,
                thread_id=thread_id,
                case_id=str(record.get("case_id", "")),
                company_id=str(record.get("company_id", "")),
                final_decision=str(record.get("final_decision", "NO_DECISION")),
                payload_hash=str(record.get("payload_hash", "")),
                inputs_sha256=str(record.get("inputs_sha256", "")),
                record_json=dict(record),
                audit_json=list(record.get("audit") or []),
            )
            session.add(row)
            session.commit()
        return decision_id

    def list_decisions(self, user_id: str) -> list[dict[str, Any]]:
        with self._sessions() as session:
            rows = session.scalars(
                select(CommitteeDecisionRow)
                .where(CommitteeDecisionRow.user_id == user_id)
                .order_by(CommitteeDecisionRow.created_at.desc())
            ).all()
            return [dict(r.record_json) for r in rows]
