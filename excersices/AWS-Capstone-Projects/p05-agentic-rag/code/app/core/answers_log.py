"""Append every question and reply to a local diary file (site: answers_log.md). Off when the path is empty.

The file stays on your machine: code/.gitignore lists it. Compare runs by reading the file.
"""

from datetime import datetime
from pathlib import Path


def append_answer(path: str, question: str, reply: str, journey: str, now: datetime | None = None) -> bool:
    """Append one entry. Returns False, and writes nothing, when the path is empty (logging off)."""
    if not path:
        return False
    stamp = (now or datetime.now()).strftime("%Y-%m-%d %H:%M")
    entry = f"## {stamp} {question}\n\n{reply}\n\n`{journey}`\n\n"
    with Path(path).open("a", encoding="utf-8") as log:
        log.write(entry)
    return True
