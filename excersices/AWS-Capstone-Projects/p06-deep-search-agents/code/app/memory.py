"""Cross-run memory: reliable sources from earlier runs, kept per user in SQLite (ADR-012).
A remembered source is a lead, not evidence. The report lists it, and a run must still fetch and read it before any claim
can use it. Every read and write filters on user_id, which comes from the caller and is never chosen by a model.
The table holds the URL, domain, check key, score and date only. It never holds page text."""
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

USER_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
RELIABLE_MIN = 0.6  # the weighted reliability score (checks/reliability.py) a source needs to be remembered
KEEP_DAYS = 365
SCHEMA = """CREATE TABLE IF NOT EXISTS leads (
    user_id TEXT NOT NULL, url TEXT NOT NULL, domain TEXT NOT NULL, check_key TEXT NOT NULL,
    reliability REAL NOT NULL, seen_on TEXT NOT NULL, PRIMARY KEY (user_id, url, check_key))"""


@dataclass(frozen=True)
class Lead:
    url: str
    domain: str
    check_key: str
    reliability: float
    seen_on: date


def check_user(user_id: str | None) -> str:
    if not USER_RE.fullmatch(user_id or ""):
        raise ValueError("user_id must be 1 to 64 letters, digits, dots, dashes or underscores")
    return user_id or ""


class SourceMemory:
    def __init__(self, path: Path | str) -> None:
        self._path = str(path)
        Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self._path)) as db, db:
            db.execute(SCHEMA)

    def remember(self, user_id: str | None, rows: list[tuple[str, str, str, float]], on: date) -> int:
        """Keep the rows (url, domain, check key, score) whose score is at least RELIABLE_MIN. Returns how many were kept."""
        user = check_user(user_id)
        kept = [(user, url, domain, key, score, on.isoformat()) for url, domain, key, score in rows if score >= RELIABLE_MIN]
        with closing(sqlite3.connect(self._path)) as db, db:
            db.executemany(
                "INSERT INTO leads VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (user_id, url, check_key) "
                "DO UPDATE SET reliability = excluded.reliability, seen_on = excluded.seen_on",
                kept,
            )
        return len(kept)

    def recall(self, user_id: str | None, today: date, limit: int = 10) -> list[Lead]:
        """This user's leads seen within KEEP_DAYS, best score first."""
        user = check_user(user_id)
        since = (today - timedelta(days=KEEP_DAYS)).isoformat()
        with closing(sqlite3.connect(self._path)) as db, db:
            rows = db.execute(
                "SELECT url, domain, check_key, reliability, seen_on FROM leads "
                "WHERE user_id = ? AND seen_on >= ? ORDER BY reliability DESC, url LIMIT ?",
                (user, since, limit),
            ).fetchall()
        return [Lead(url, domain, key, score, date.fromisoformat(seen)) for url, domain, key, score, seen in rows]


def leads_section(leads: list[Lead]) -> str:
    """Markdown for the report. Says plainly that these are leads, not evidence, and that no verdict used them."""
    if not leads:
        return ""
    lines = [
        "",
        "## Leads from your earlier runs (not evidence)",
        "",
        "These sources scored well in an earlier run for you. No verdict above used them. Re-check each one before you rely on it.",
        "",
    ]
    lines += [f"- {lead.url} (check {lead.check_key}, score {lead.reliability:.2f}, seen {lead.seen_on.isoformat()})" for lead in leads]
    return "\n".join(lines) + "\n"
