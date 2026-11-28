"""Restart-safe decisions: the pending review and the decision live in SQLite. A BLOCKED review cannot be approved."""

from datetime import UTC, datetime

import pytest

from app.gate import decide, payload_hash_of
from app.schemas import RiskReview, Vendor
from app.site.data import load_requirements
from app.site.decisions import DecisionStore, payload_hash
from app.site.scorecard import run_case
from app.site.data import load_gold

REVIEWERS = frozenset({"ravi-security"})
CASES = {c["case_id"]: c for c in load_gold()["assessments"]}


def _assessment(case_id: str):
    return run_case(CASES[case_id], load_requirements())


def test_pending_review_and_decision_survive_a_restart(tmp_path):
    db = str(tmp_path / "decisions.sqlite3")
    digest = DecisionStore(db).save_pending("rev-1", "asha", _assessment("parakeet-t3-security"))
    restarted = DecisionStore(db)  # a new object: nothing from the first one is held in memory
    assert restarted.get("rev-1")["status"] == "pending"
    done = restarted.decide("rev-1", reviewer_id="ravi-security", decision="approved",
                            payload_hash_given=digest, reviewers=REVIEWERS)
    assert done["status"] == "approved" and done["reviewer_id"] == "ravi-security"
    assert DecisionStore(db).get("rev-1")["status"] == "approved"


def test_the_requester_cannot_decide_their_own_review(tmp_path):
    store = DecisionStore(str(tmp_path / "d.sqlite3"))
    digest = store.save_pending("rev-2", "ravi-security", _assessment("parakeet-t2-security"))
    with pytest.raises(ValueError, match="requester"):
        store.decide("rev-2", reviewer_id="ravi-security", decision="approved",
                     payload_hash_given=digest, reviewers=REVIEWERS)


def test_only_a_configured_reviewer_can_decide(tmp_path):
    store = DecisionStore(str(tmp_path / "d.sqlite3"))
    digest = store.save_pending("rev-3", "asha", _assessment("parakeet-t2-security"))
    with pytest.raises(ValueError, match="configured reviewer"):
        store.decide("rev-3", reviewer_id="someone-else", decision="approved",
                     payload_hash_given=digest, reviewers=REVIEWERS)


def test_a_wrong_payload_hash_is_refused(tmp_path):
    store = DecisionStore(str(tmp_path / "d.sqlite3"))
    store.save_pending("rev-4", "asha", _assessment("parakeet-t2-security"))
    with pytest.raises(ValueError, match="payload hash"):
        store.decide("rev-4", reviewer_id="ravi-security", decision="approved",
                     payload_hash_given="0" * 64, reviewers=REVIEWERS)


def test_a_blocked_review_can_be_rejected_but_not_approved(tmp_path):
    store = DecisionStore(str(tmp_path / "d.sqlite3"))
    digest = store.save_pending("rev-5", "asha", _assessment("quilldesk-t3-security"))
    with pytest.raises(ValueError, match="BLOCKED"):
        store.decide("rev-5", reviewer_id="ravi-security", decision="approved",
                     payload_hash_given=digest, reviewers=REVIEWERS)
    done = store.decide("rev-5", reviewer_id="ravi-security", decision="rejected",
                        payload_hash_given=digest, reviewers=REVIEWERS)
    assert done["status"] == "rejected"


def test_a_decision_is_recorded_once(tmp_path):
    store = DecisionStore(str(tmp_path / "d.sqlite3"))
    digest = store.save_pending("rev-6", "asha", _assessment("parakeet-t2-security"))
    store.decide("rev-6", reviewer_id="ravi-security", decision="approved",
                 payload_hash_given=digest, reviewers=REVIEWERS)
    with pytest.raises(ValueError, match="already"):
        store.decide("rev-6", reviewer_id="ravi-security", decision="rejected",
                     payload_hash_given=digest, reviewers=REVIEWERS)


def test_the_hash_changes_when_a_verdict_changes_and_not_otherwise():
    base = _assessment("parakeet-t2-security")
    assert payload_hash(base) == payload_hash(base.model_copy(update={"trace": []}))
    changed = base.results[0].model_copy(update={"verdict": "UNKNOWN"})
    assert payload_hash(base) != payload_hash(base.model_copy(update={"results": [changed, *base.results[1:]]}))


def test_the_v1_gate_refuses_to_approve_a_blocked_review():
    review = RiskReview(
        review_id="v1-1", user_id="asha", vendor=Vendor(vendor_id="v", name="n", domain="a.example.test",
                                                       service_description="s"),
        risk_level="high", outcome="BLOCKED", needs_human_approval=True, generated_at=datetime.now(UTC))
    with pytest.raises(ValueError, match="BLOCKED"):
        decide(review, reviewer_id="ravi", decision="approved", payload_hash=payload_hash_of(review))
