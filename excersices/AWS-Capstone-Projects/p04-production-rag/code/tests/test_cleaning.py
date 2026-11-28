"""Text cleaning: ligatures, hyphen breaks, one rupee form, footers, repeated headers, CSV rows."""

import pytest

from app.ingest.cleaning import csv_row_to_text, normalise_text, strip_repeated_lines


def test_ligatures_and_fullwidth_digits_are_normalised() -> None:
    assert normalise_text("ﬂights ５ days") == "flights 5 days"


@pytest.mark.parametrize("raw", ["Rs. 3,000", "INR 3000", "₹3,000", "Rs.3000"])
def test_rupee_amounts_have_one_form(raw: str) -> None:
    assert normalise_text(f"Fee: {raw}.") == "Fee: ₹3000."


def test_hyphenated_line_break_is_joined() -> None:
    assert normalise_text("Submit the reimburse-\nment form.") == "Submit the reimbursement form."


def test_page_footer_line_is_removed() -> None:
    assert normalise_text("Page 2 of 7\nBody text.") == "Body text."


def test_repeated_footer_is_removed_and_body_is_kept() -> None:
    # Body lines differ in words. Only page counters ("Page 2 of 3") are blanked when comparing lines.
    pages = [
        f"Travel policy\nClaims need {word}.\nInternal - FIN-007\nPage {n} of 3"
        for n, word in ((1, "receipts"), (2, "approval"), (3, "photos"))
    ]
    cleaned = strip_repeated_lines(pages)
    assert all("FIN-007" not in page and "Page" not in page for page in cleaned)
    assert "Claims need approval." in cleaned[1]


def test_numbered_lines_that_differ_only_in_a_digit_are_kept() -> None:
    # Before the fix, digits were blanked, so "Rule 1" to "Rule 4" looked like one repeated footer and were removed.
    pages = [f"Rule {n} applies here.\nClause text {n}." for n in (1, 2, 3, 4)]
    cleaned = strip_repeated_lines(pages)
    assert cleaned[0] == "Rule 1 applies here.\nClause text 1."
    assert cleaned[3] == "Rule 4 applies here.\nClause text 4."


def test_single_page_is_left_alone() -> None:
    assert strip_repeated_lines(["Internal - FIN-007\nOnly page."]) == ["Internal - FIN-007\nOnly page."]


def test_csv_row_keeps_column_names() -> None:
    text = csv_row_to_text(["sku", "name", "price_inr"], ["NM-PHN-4821", "Nimbu Volt 5G", "18999"])
    assert text == "sku: NM-PHN-4821; name: Nimbu Volt 5G; price_inr: 18999"


def test_csv_row_with_wrong_width_fails() -> None:
    with pytest.raises(ValueError):
        csv_row_to_text(["sku", "price_inr"], ["NM-PHN-4821"])
