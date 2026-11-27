"""Second-labeller check. Kappa by hand on a 10-case sample, refusal of blank labels, and the 50-case gate rule."""
from pathlib import Path

import pytest

from app.eval.labeller import MIN_GATE_SAMPLE, compare_labels, load_second_labels
from tests.helpers import FIXTURES

TEMPLATE = FIXTURES / "second_labeller_sample.json"


def _write(tmp_path: Path, rows: str) -> Path:
    path = tmp_path / "second.json"
    path.write_text(rows, encoding="utf-8")
    return path


def test_the_blind_template_is_refused_until_the_second_labeller_fills_it():
    with pytest.raises(ValueError, match="KYC-003"):
        load_second_labels(TEMPLATE)


def test_an_unknown_label_is_refused(tmp_path):
    path = _write(tmp_path, '[{"case_id": "KYC-003", "second_label": "maybe"}]')
    with pytest.raises(ValueError, match="not one of"):
        load_second_labels(path)


def test_a_case_labelled_twice_is_refused(tmp_path):
    path = _write(tmp_path, '[{"case_id": "KYC-003", "second_label": "approve"},'
                            ' {"case_id": "KYC-003", "second_label": "refer"}]')
    with pytest.raises(ValueError, match="twice"):
        load_second_labels(path)


def test_perfect_agreement_on_ten_cases_has_kappa_one_but_is_not_gate_ready():
    policy = {f"KYC-{i:03d}": "approve" for i in range(1, 11)}
    report = compare_labels(policy, dict(policy))
    assert (report.sample, report.agreement, report.kappa) == (10, 1.0, 1.0)
    assert report.gate_ready is False  # below MIN_GATE_SAMPLE, so reported, not gated


def test_kappa_on_ten_cases_worked_by_hand():
    # Policy: 5 approve, 5 reject. Second labeller disagrees on KYC-005 and KYC-010 only.
    # Observed agreement 8/10 = 0.8. Chance: 0.5 * 0.5 + 0.5 * 0.5 = 0.5. Kappa = (0.8 - 0.5) / (1 - 0.5) = 0.6.
    policy = {f"KYC-{i:03d}": ("approve" if i <= 5 else "reject") for i in range(1, 11)}
    second = dict(policy)
    second["KYC-005"], second["KYC-010"] = "reject", "approve"
    report = compare_labels(policy, second)
    assert report.agreement == pytest.approx(0.8)
    assert report.kappa == pytest.approx(0.6)
    assert len(report.disagreements) == 2


def test_fifty_cases_is_the_point_where_kappa_can_gate():
    policy = {f"KYC-{i:03d}": "refer" for i in range(1, MIN_GATE_SAMPLE + 1)}
    assert compare_labels(policy, dict(policy)).gate_ready is True


def test_no_shared_case_is_refused():
    with pytest.raises(ValueError, match="no case"):
        compare_labels({"KYC-001": "approve"}, {"KYC-002": "approve"})
