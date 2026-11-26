"""Dev stand-ins for the caller's identity and role. Production maps the Entra ID token's sub and roles claims here.

Both headers are plain request headers, so any caller can send them. They are not authentication
(DESIGN.md section 12, item 9).
"""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException

REVIEWER_ROLE = "reviewer"


def get_current_user(x_user_id: Annotated[str | None, Header()] = None) -> UUID:
    """The header must be a UUID. It is the only place user_id enters the app."""
    if not x_user_id:
        raise HTTPException(status_code=401, detail="missing X-User-Id")
    try:
        return UUID(x_user_id)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="invalid X-User-Id") from exc


def get_current_roles(x_user_roles: Annotated[str | None, Header()] = None) -> frozenset[str]:
    """Comma-separated roles, for example 'reviewer'. Kept apart from the user id: owning a claim grants no role."""
    return frozenset(part.strip() for part in (x_user_roles or "").split(",") if part.strip())


def require_reviewer(
    user_id: UUID = Depends(get_current_user),
    roles: frozenset[str] = Depends(get_current_roles),
) -> UUID:
    """403 unless the caller holds the reviewer role. The role is checked before any claim lookup."""
    if REVIEWER_ROLE not in roles:
        raise HTTPException(status_code=403, detail="reviewer role required")
    return user_id
