"""Retention for one user's stored files (site 9.5). Dry run by default: it lists what is due and deletes nothing.

The keep window is an argument, not a constant: the retention period is a policy decision (DESIGN section 12, item 10).
Only one user's folder is ever scanned, so a purge cannot reach another user's rows.
"""

import re
from datetime import datetime, timedelta
from pathlib import Path

SAFE_OWNER = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def files_due(root: Path, owner: str, keep_days: int, now: datetime) -> list[Path]:
    if not SAFE_OWNER.fullmatch(owner):
        raise ValueError(f"unsafe user_id {owner!r}")
    if keep_days < 1:
        raise ValueError("keep_days must be at least 1")
    folder = root / owner
    if not folder.is_dir():
        return []
    cutoff = now.timestamp() - timedelta(days=keep_days).total_seconds()
    return sorted(p for p in folder.glob("*.json") if p.stat().st_mtime < cutoff)


def purge(root: Path, owner: str, keep_days: int, now: datetime, dry_run: bool = True) -> list[Path]:
    due = files_due(root, owner, keep_days, now)
    if not dry_run:
        for path in due:
            path.unlink()
    return due
