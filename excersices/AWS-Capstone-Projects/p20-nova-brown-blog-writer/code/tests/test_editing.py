"""Human-feedback edits: whole article and selected lines. Offline. Phase 4 tests (Stage 4.3)."""

from __future__ import annotations

import asyncio

import pytest

from app.tools.editing import edit_selection, edit_whole, splice_lines
from tests.fakes import scripted_llm

DRAFT = "Line one [S1].\n\nLine three [S2]."


def test_splice_replaces_inclusive_line_range():
    assert splice_lines("a\nb\nc", 2, 2, "B1\nB2") == "a\nB1\nB2\nc"


def test_splice_rejects_a_range_outside_the_article():
    with pytest.raises(ValueError, match="outside the article"):
        splice_lines("a\nb", 2, 5, "x")


def test_selected_edit_changes_only_the_selected_line():
    result = asyncio.run(
        edit_selection(DRAFT, 3, 3, "Make it shorter.", scripted_llm(["Line three, shorter [S2]."]))
    )
    assert result == "Line one [S1].\n\nLine three, shorter [S2]."


def test_selected_edit_refuses_a_bad_range_before_calling_the_model():
    llm = scripted_llm(["never used"])
    with pytest.raises(ValueError, match="outside the article"):
        asyncio.run(edit_selection(DRAFT, 1, 9, "x", llm))


def test_whole_edit_returns_the_model_reply():
    result = asyncio.run(edit_whole(DRAFT, "Tighten the intro.", scripted_llm(["Edited [S1]."])))
    assert result == "Edited [S1]."


def test_empty_edit_reply_raises():
    with pytest.raises(ValueError, match="empty reply"):
        asyncio.run(edit_whole(DRAFT, "x", scripted_llm(["  "])))
