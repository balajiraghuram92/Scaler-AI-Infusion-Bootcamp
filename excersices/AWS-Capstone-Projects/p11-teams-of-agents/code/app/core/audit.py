"""Audit events and canonical hashes. Each node run appends events to graph state."""

import hashlib
import json
from datetime import datetime, timezone
from typing import Any


def audit_event(seq: int, node: str, kind: str, run_key: str, actor: str, **detail: Any) -> dict[str, Any]:
    return {
        "seq": seq,
        "node": node,
        "kind": kind,
        "run_key": run_key,
        "actor": actor,
        "at": datetime.now(timezone.utc).isoformat(),
        "detail": detail,
    }


def canonical_sha256(obj: Any) -> str:
    """Same content, same digest: sorted keys and compact separators."""
    blob = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
