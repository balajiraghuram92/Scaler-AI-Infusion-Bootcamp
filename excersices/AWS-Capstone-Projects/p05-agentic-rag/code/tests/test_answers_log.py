"""The answers log appends one entry per question, and an empty path writes nothing."""

from datetime import datetime
from pathlib import Path

from app.core.answers_log import append_answer

WHEN = datetime(2026, 11, 27, 10, 30)


def test_each_question_is_appended_with_its_reply_and_journey(tmp_path: Path):
    log = tmp_path / "answers_log.md"

    assert append_answer(str(log), "How much is overtime?", "5 credits.", "route=pdf", now=WHEN) is True
    append_answer(str(log), "Who won?", "Ada Vance.", "route=web", now=WHEN)

    text = log.read_text(encoding="utf-8")
    assert text.count("## 2026-11-27 10:30") == 2
    assert "How much is overtime?" in text and "`route=pdf`" in text
    assert "Ada Vance." in text


def test_an_empty_path_turns_logging_off(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    assert append_answer("", "question", "reply", "journey") is False
    assert list(tmp_path.iterdir()) == []
