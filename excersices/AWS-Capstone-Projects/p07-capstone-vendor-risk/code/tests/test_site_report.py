"""The review file: outcome line, six questions for LedgerLens at T3, no sign-off for BLOCKED, and the approval wording rule."""

from app.site.data import load_gold, load_requirements
from app.site.report import render
from app.site.scorecard import run_case
from tests.site_helpers import vendor

CASES = {c["case_id"]: c for c in load_gold()["assessments"]}


def test_blocked_report_offers_no_sign_off_and_asks_six_questions():
    result = run_case(CASES["ledgerlens-t3-security"], load_requirements())
    text = render(result, vendor("ledgerlens"))
    assert "**Outcome: BLOCKED.**" in text
    assert "Sign-off is not offered" in text
    assert len(result.questions) == 6


def test_the_word_approved_never_describes_the_vendor_in_the_report():
    result = run_case(CASES["parakeet-t3-security"], load_requirements())
    text = render(result, vendor("parakeet"))
    assert "**Outcome: CONDITIONAL.**" in text
    cleaned = text.replace("approved-vendor-list", "").replace("Approved Vendor List", "").lower()
    assert "approved" not in cleaned
