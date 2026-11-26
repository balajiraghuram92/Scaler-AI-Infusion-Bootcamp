"""Tenant id validation. The tenant id comes from the request header, never from the LLM."""

import re

_TENANT_RE = re.compile(r"[a-z0-9][a-z0-9-]{1,63}")


def check_tenant_id(value: str | None) -> str:
    if not value or not _TENANT_RE.fullmatch(value):
        raise ValueError("tenant id must be 2 to 64 lowercase letters, digits or hyphens")
    return value
