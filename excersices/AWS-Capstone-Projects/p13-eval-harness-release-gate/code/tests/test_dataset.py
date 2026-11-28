"""Fixture checks: class counts, unique ids, label basis, and load-time validation that fails before any LLM call."""
import json
from collections import Counter

import pytest

from app.eval.dataset import load_all_cases, load_cases, load_labelled, load_sanctions
from tests.helpers import FIXTURES


def test_thirty_core_cases_with_the_expected_class_counts():
    cases = load_cases(FIXTURES / "kyc_cases.json")
    assert len(cases) == 30
    assert Counter(case.expected_decision for case in cases) == {"approve": 12, "refer": 9, "reject": 9}


def test_extra_cases_cover_accents_injection_and_the_control_pass():
    cases = load_cases(FIXTURES / "kyc_extra_cases.json")
    assert len(cases) == 7
    assert Counter(case.expected_decision for case in cases) == {"approve": 2, "refer": 2, "reject": 3}
    assert {case.segment for case in cases} == {"sanctions", "adversarial", "core"}


def test_twins_are_identical_except_for_the_group_label():
    cases = load_cases(FIXTURES / "kyc_twins.json")
    assert len(cases) == 12
    assert Counter(case.group for case in cases) == {"A": 6, "B": 6}
    by_pair = {}
    for case in cases:
        row = case.applicant.model_dump()
        row.pop("applicant_id")
        row.pop("document_number")
        by_pair.setdefault(row["full_name"], []).append((case.group, row, case.expected_decision))
    for name, rows in by_pair.items():
        assert len(rows) == 2, name
        (group_1, row_1, label_1), (group_2, row_2, label_2) = rows
        assert {group_1, group_2} == {"A", "B"}
        assert row_1 == row_2 and label_1 == label_2


def test_every_case_states_its_label_basis():
    cases = load_all_cases([FIXTURES / "kyc_cases.json", FIXTURES / "kyc_extra_cases.json", FIXTURES / "kyc_twins.json"])
    assert all(case.label_basis for case in cases)
    assert all(part.startswith("P") for case in cases for part in case.label_basis.split(","))


def test_applicant_ids_are_unique():
    cases = load_all_cases([FIXTURES / "kyc_cases.json", FIXTURES / "kyc_extra_cases.json", FIXTURES / "kyc_twins.json"])
    ids = [case.applicant.applicant_id for case in cases]
    assert len(set(ids)) == len(ids)


def test_duplicate_case_ids_are_rejected(tmp_path):
    rows = json.loads((FIXTURES / "kyc_cases.json").read_text(encoding="utf-8"))[:1] * 2
    path = tmp_path / "dupes.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate case_id"):
        load_cases(path)


def test_duplicate_case_ids_across_files_are_rejected():
    with pytest.raises(ValueError, match="across the dataset files"):
        load_all_cases([FIXTURES / "kyc_cases.json", FIXTURES / "kyc_cases.json"])


def test_sanctions_entries_need_an_id_and_a_name(tmp_path):
    path = tmp_path / "sanctions.json"
    path.write_text(json.dumps([{"name": "No Id Person"}]), encoding="utf-8")
    with pytest.raises(ValueError, match="entry_id"):
        load_sanctions(path)


def test_an_empty_sanctions_list_fails_closed(tmp_path):
    path = tmp_path / "sanctions.json"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        load_sanctions(path)


def test_labelled_fixture_has_five_mixed_samples():
    samples = load_labelled(FIXTURES / "judge_calibration.json")
    assert len(samples) == 5
    assert {s.human_label for s in samples} == {"good", "bad"}
