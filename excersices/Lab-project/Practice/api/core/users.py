import os
import secrets
import uuid
from collections.abc import Generator
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, Header, HTTPException
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import DeclarativeBase,Mapped,Session,mapped_column,sessionmaker
from sqlalchemy.dialects.postgresql import JSONB
load_dotenv(override=True)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL  is not yet set in .env")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False,autocommit=False)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(
        primary_key = True, 
        server_default = text("gen_random_uuid()"),
        )

    display_name: Mapped[str] = mapped_column(nullable=False)

    has_prefs: Mapped[bool] = mapped_column(
        nullable = False,
        server_default = text("false"),
    )
    prefs:Mapped[dict[str, Any] | None] = mapped_column(JSONB,nullable=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def list_users(db: Session) -> list[dict]:
    users = db.scalars(select(User).order_by(User.display_name)).all()
    return [
        {"user_id": str(u.user_id), "display_name": u.display_name} for u in users
    ]

def get_current_user(
        x_user_id : str | None = Header(default=None),
        db: Session = Depends(get_db),
) -> User:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="Missing X-User-Id header")

    try:
        user_uuid = uuid.UUID(x_user_id)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid X-User-Id format")

    user = db.get(User, user_uuid)
    if user is None:
        raise HTTPException(status_code=401, detail="Unknown user")

    return user

def require_admin(x_admin_key:str | None = Header(default=None))-> None:
    """
    Dev admin gueard via X_Admin-Key. Replace with Entro ID RBAC role check in prod.
    """
    expected = (os.getenv("ADMIN_API_KEY") or "").strip()
    if not expected or not x_admin_key or not secrets.compare_digest(x_admin_key, expected):
        raise HTTPException(status_code=403, detail="Admin access required")

def save_user_prefs(user_id:uuid.UUID, prefs: dict[str,Any]) -> None:
    with SessionLocal() as db:
        user = db.get(User, user_id)
        if user is not None:
            user.has_prefs = True
            user.prefs = prefs
            db.commit()