"""Role-based access control derived ONLY from Depends(get_current_user) (never headers or LLM)."""

from typing import Literal

from fastapi import Depends, HTTPException

from core.users import User, get_current_user

ClaimRole = Literal["claimant", "reviewer"]
ROLES = frozenset({"claimant", "reviewer"})


# PATCH-POINT SA7-a (role check): Derive role ONLY from the authenticated DB User (`Depends(get_current_user)`).
# X-User-Roles headers and LLM outputs are never read. Fail closed to "claimant".
def role_for_user(user: User) -> ClaimRole:
    raw_role = str((user.prefs or {}).get("role") or "claimant").strip().lower()
    if raw_role == "reviewer":
        return "reviewer"
    return "claimant"


def require_reviewer(user: User = Depends(get_current_user)) -> User:
    if role_for_user(user) != "reviewer":
        raise HTTPException(status_code=403, detail="reviewer role required")
    return user
