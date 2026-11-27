"""Brown's writer and reviewer: empty replies fail, reviews are capped at five. Offline. Phase 4 tests."""

from __future__ import annotations

import asyncio
import json

import pytest

from app.tools.writing import review_draft, write_draft
from tests.fakes import DRAFT_CITED, load_brief, scripted_llm, style_guide_text, trusted_sources


def test_empty_draft_raises():
    with pytest.raises(ValueError, match="empty draft"):
        asyncio.run(write_draft(load_brief(), style_guide_text(), trusted_sources(), scripted_llm(["   "])))


def test_review_is_capped_at_five_items_in_code():
    six_reviews = {
        "reviews": [
            {"profile": "article", "location": f"Paragraph {i}", "comment": "Fix it."} for i in range(1, 7)
        ]
    }
    review = asyncio.run(
        review_draft(DRAFT_CITED, style_guide_text(), trusted_sources(), scripted_llm([json.dumps(six_reviews)]))
    )
    assert len(review.reviews) == 5
    assert review.passed is False


def test_empty_review_list_means_passed():
    review = asyncio.run(
        review_draft(DRAFT_CITED, style_guide_text(), trusted_sources(), scripted_llm(['{"reviews": []}']))
    )
    assert review.passed is True


def test_bad_review_reply_raises_value_error():
    with pytest.raises(ValueError, match="Review"):
        asyncio.run(review_draft(DRAFT_CITED, style_guide_text(), trusted_sources(), scripted_llm(["looks fine"])))


def test_write_draft_returns_the_model_text_stripped():
    text = asyncio.run(
        write_draft(load_brief(), style_guide_text(), trusted_sources(), scripted_llm([f"  {DRAFT_CITED}  "]))
    )
    assert text == DRAFT_CITED
