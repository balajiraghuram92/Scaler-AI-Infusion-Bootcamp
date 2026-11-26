"""Audit trail entries. Each graph node returns the full list with one entry appended."""

from datetime import datetime, timezone


def append_audit(
    audit: list[dict],
    *,
    step: str,
    user_id: str,
    summary: str,
    tokens: int = 0,
) -> list[dict]:
    entry = {
        "step": step,
        "user_id": user_id,
        "at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "tokens": tokens,
    }
    return [*audit, entry]
