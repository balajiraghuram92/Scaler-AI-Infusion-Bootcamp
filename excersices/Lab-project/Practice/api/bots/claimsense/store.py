"""Claim persistence: PostgreSQL in live app, InMemoryClaimStore fake in offline tests."""

import uuid
from datetime import datetime, timezone
from typing import Any, Protocol

from sqlalchemy import DateTime, Engine, String, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class ClaimRow(Base):
    __tablename__ = "claimsense_claims"

    claim_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    policy_id: Mapped[str] = mapped_column(String(32), nullable=False)
    incident_date: Mapped[str] = mapped_column(String(16), nullable=False)
    claimed_amount: Mapped[str] = mapped_column(String(32), nullable=False)
    payable: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    claim_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


def create_schema(engine: Engine) -> None:
    Base.metadata.create_all(engine)


class ClaimStore(Protocol):
    def save_claim(self, *, owner_id: str, claim: dict[str, Any]) -> str: ...
    def list_claims(self, owner_id: str) -> list[dict[str, Any]]: ...


class InMemoryClaimStore:
    def __init__(self) -> None:
        self.claims: list[dict[str, Any]] = []

    def save_claim(self, *, owner_id: str, claim: dict[str, Any]) -> str:
        cid = str(claim.get("claim_id") or f"CLM-{uuid.uuid4().hex[:8].upper()}")
        self.claims.append({**claim, "claim_id": cid, "owner_id": owner_id})
        return cid

    def list_claims(self, owner_id: str) -> list[dict[str, Any]]:
        return [c for c in self.claims if c["owner_id"] == owner_id]


class PostgresClaimStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def save_claim(self, *, owner_id: str, claim: dict[str, Any]) -> str:
        cid = str(claim.get("claim_id") or f"CLM-{uuid.uuid4().hex[:8].upper()}")
        with self._sessions() as session:
            session.add(
                ClaimRow(
                    claim_id=cid,
                    owner_id=owner_id,
                    policy_id=str(claim.get("policy_id", "")),
                    incident_date=str(claim.get("incident_date", "")),
                    claimed_amount=str(claim.get("claimed_amount", "0")),
                    payable=str(claim.get("payable", "0.00")),
                    status=str(claim.get("status", "")),
                    decision=str(claim.get("decision", "")),
                    payload_hash=str(claim.get("payload_hash", "")),
                    claim_json=dict(claim),
                )
            )
            session.commit()
        return cid

    def list_claims(self, owner_id: str) -> list[dict[str, Any]]:
        with self._sessions() as session:
            rows = session.scalars(
                select(ClaimRow)
                .where(ClaimRow.owner_id == owner_id)
                .order_by(ClaimRow.created_at.desc())
            ).all()
            return [dict(r.claim_json) for r in rows]
