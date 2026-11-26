"""Fixture checks: class counts, unique ids, and load-time validation that fails before any LLM call."""
import json
from collections import Counter

import pytest

from app.eval.dataset import load_cases, load_labelled, load_sanctions
from tests.helpers import FIXTURES


def test_thirty_cases_with_the_expected_class_counts():
    cases = load_cases(FIXTURES / "kyc_cases.json")
    assert len(cases) == 30
    assert Counter(case.expected_decision for case in cases) == {"approve": 12, "refer": 9, "reject": 9}


def test_applicant_ids_are_unique():
    cases = load_cases(FIXTURES / "kyc_cases.json")
    ids = [case.applicant.applicant_id for case in cases]
    assert len(set(ids)) == len(ids)


def test_duplicate_case_ids_are_rejected(tmp_path):
    rows = json.loads((FIXTURES / "kyc_cases.json").read_text(encoding="utf-8"))[:1] * 2
    path = tmp_path / "dupes.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate case_id"):
        load_cases(path)


def test_sanctions_entries_need_an_id_and_a_name(tmp_path):
    path = tmp_path / "sanctions.json"
    path.write_text(json.dumps([{"name": "No Id Person"}]), encoding="utf-8")
    with pytest.raises(ValueError, match="entry_id"):
        load_sanctions(path)


def test_labelled_fixture_has_five_mixed_samples():
    samples = load_labelled(FIXTURES / "judge_calibration.json")
    assert len(samples) == 5
    assert {s.human_label for s in samples} == {"good", "bad"}
