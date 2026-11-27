"""LLM judge and calibration, with a scripted judge. Agreement at 0.8 passes; 0.6 fails.
calibration.py is a Phase 5.2 module, so its import sits inside the calibration tests (Stage 5.1 can run first)."""
import json

from app.eval.judge import judge_rationale
from tests.helpers import FIXTURES, fake_llm


def verdict(passes: bool) -> str:
    return json.dumps({"score": 5 if passes else 2, "passes": passes, "reason": "scripted judge"})


def samples():
    from app.eval.dataset import load_labelled  # Phase 3 module

    return load_labelled(FIXTURES / "judge_calibration.json")  # labels: good, bad, good, bad, good


def test_calibration_passes_at_four_of_five():
    from app.eval.calibration import calibrate

    llm = fake_llm(verdict(True), verdict(False), verdict(True), verdict(True), verdict(True))  # sample 4 wrong
    result = calibrate(llm, samples())
    assert result.agreement == 0.8
    assert result.passed is True
    assert len(result.disagreements) == 1
    # Judge labels good,bad,good,good,good against human good,bad,good,bad,good.
    # observed 0.8, chance 0.6*0.8 + 0.4*0.2 = 0.56, so kappa = 0.24 / 0.44 = 0.5455.
    assert result.kappa == 0.5455


def test_calibration_fails_at_three_of_five():
    from app.eval.calibration import calibrate

    llm = fake_llm(*[verdict(True)] * 5)  # passes everything, so both bad samples are wrong
    result = calibrate(llm, samples())
    assert result.agreement == 0.6
    assert result.passed is False


def test_unparseable_judge_output_counts_as_not_passing():
    from app.eval.calibration import calibrate

    llm = fake_llm("not json", verdict(False), verdict(True), verdict(False), verdict(True))
    result = calibrate(llm, samples())
    assert result.agreement == 0.8
    assert result.disagreements == ["sample 1: human=good, judge_passes=False"]


def test_judge_returns_none_for_bad_output_and_a_verdict_for_good_output():
    assert judge_rationale(fake_llm("nope"), "rationale text", "facts") is None
    good = judge_rationale(fake_llm(verdict(True)), "rationale text", "facts")
    assert good is not None and good.passes is True and good.score == 5
