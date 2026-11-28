"""Signed bearer tokens (DESIGN.md section 12, item 15). The user id and the role come only from a verified token.

Token = base64url(JSON payload) + "." + base64url(HMAC-SHA256(secret, payload part)). Payload keys: sub (user id),
role ("claimant" or "reviewer") and exp (Unix seconds). Stdlib only. Production replaces this with Entra ID tokens
(ADR-009). The X-User-Id and X-User-Roles headers are ignored: they are not read anywhere.
"""

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request

REVIEWER_ROLE = "reviewer"
CLAIMANT_ROLE = "claimant"
ROLES = frozenset({CLAIMANT_ROLE, REVIEWER_ROLE})
MIN_SECRET_LENGTH = 32


@dataclass(frozen=True)
class Identity:
    user_id: UUID
    role: str


def check_secret(secret: str | None) -> str:
    """Fail fast: a missing or short secret raises ValueError at startup, never a weak default."""
    value = (secret or "").strip()
    if not value:
        raise ValueError("CLAIMSENSE_TOKEN_SECRET is not set")
    if len(value) < MIN_SECRET_LENGTH:
        raise ValueError(f"CLAIMSENSE_TOKEN_SECRET must be at least {MIN_SECRET_LENGTH} characters")
    return value


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(secret: str, body: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest()
    return _b64(digest)


def issue_token(secret: str, user_id: UUID, role: str = CLAIMANT_ROLE, ttl_seconds: int = 3600) -> str:
    """Mint a token. Used by tests and by a local dev script; production tokens come from the identity provider."""
    if role not in ROLES:
        raise ValueError(f"unknown role: {role}")
    payload = {"sub": str(user_id), "role": role, "exp": int(time.time()) + ttl_seconds}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return f"{body}.{_sign(check_secret(secret), body)}"


def verify_token(secret: str, token: str, now: float | None = None) -> Identity:
    """Return the identity, or raise HTTPException 401. Checks the signature in constant time, then the expiry."""
    try:
        body, signature = token.split(".")
        expected = _sign(secret, body)  # UnicodeEncodeError for non-ASCII input, a ValueError
    except ValueError:
        raise HTTPException(status_code=401, detail="invalid token") from None
    if not hmac.compare_digest(signature, expected):
        raise HTTPException(status_code=401, detail="invalid token")
    try:
        payload = json.loads(_unb64(body))
        user_id, role, exp = UUID(payload["sub"]), payload["role"], int(payload["exp"])
    except (ValueError, KeyError, TypeError):
        raise HTTPException(status_code=401, detail="invalid token") from None
    if role not in ROLES:
        raise HTTPException(status_code=401, detail="invalid token")
    if exp <= (time.time() if now is None else now):
        raise HTTPException(status_code=401, detail="token expired")
    return Identity(user_id=user_id, role=role)


def get_identity(request: Request, authorization: Annotated[str | None, Header()] = None) -> Identity:
    """The only place identity enters the app. Missing or non-Bearer headers are 401."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="missing bearer token")
    return verify_token(request.app.state.token_secret, authorization[len("Bearer "):].strip())


def get_current_user(identity: Identity = Depends(get_identity)) -> UUID:
    return identity.user_id


def require_reviewer(identity: Identity = Depends(get_identity)) -> UUID:
    """403 unless the verified token carries the reviewer role. The role is checked before any claim lookup."""
    if identity.role != REVIEWER_ROLE:
        raise HTTPException(status_code=403, detail="reviewer role required")
    return identity.user_id
