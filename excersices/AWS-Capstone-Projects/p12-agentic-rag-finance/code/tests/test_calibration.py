"""Judge calibration on the 10 hand-labelled items (28 Nov). Offline: the scripted model answers from the labels."""

import json
from pathlib import Path

import pytest

from app.evaluation.calibration import MIN_ITEMS, CalibrationItem, judge_agreement, load_calibration
from app.evaluation.triad import JUDGES
from tests.fakes import ScriptedChatModel

FIXTURE = Path(__file__).parent / "fixtures" / "calibration" / "judge_calibration.json"
TASKS = {name: tag for name, (tag, _) in JUDGES.items()}


def reply(score: float) -> str:
    return json.dumps({"score": score, "reason": "fixture"})


def model_for(items: list[CalibrationItem], flip: dict[str, set[int]] | None = None) -> ScriptedChatModel:
    """A judge that scores each item from its label. `flip` names item positions where a judge scores the wrong side."""
    flip = flip or {}
    responses = {}
    for name, tag in TASKS.items():
        scores = []
        for index, item in enumerate(items):
            passed = item.human[name] != (index in flip.get(name, set()))
            scores.append(reply(0.9 if passed else 0.3))
        responses[tag] = scores
    return ScriptedChatModel(responses=responses)


def test_the_fixture_has_ten_items_each_with_three_labels_and_both_outcomes():
    items = load_calibration(FIXTURE)
    assert len(items) == MIN_ITEMS == 10
    for name in JUDGES:
        passes = sum(item.human[name] for item in items)
        assert 0 < passes < len(items), name  # both outcomes present for every judge


def test_a_judge_that_matches_the_labels_agrees_on_every_item():
    items = load_calibration(FIXTURE)
    assert judge_agreement(items, model_for(items)) == {name: 1.0 for name in JUDGES}


def test_an_inverted_judge_agrees_on_no_item():
    items = load_calibration(FIXTURE)
    inverted = {name: set(range(len(items))) for name in JUDGES}
    assert judge_agreement(items, model_for(items, inverted)) == {name: 0.0 for name in JUDGES}


def test_one_wrong_call_lowers_only_that_judges_agreement():
    items = load_calibration(FIXTURE)
    agreement = judge_agreement(items, model_for(items, {"groundedness": {0}}))
    assert agreement["groundedness"] == pytest.approx(0.9)
    assert agreement["context_relevance"] == 1.0
    assert agreement["answer_relevance"] == 1.0


def test_unreadable_judge_output_fails_closed_and_counts_as_a_fail(tmp_path):
    items = load_calibration(FIXTURE)
    model = model_for(items)
    model.responses[TASKS["groundedness"]] = ["looks fine to me"] * len(items)  # every groundedness reply unreadable
    agreement = judge_agreement(items, model)
    expected = sum(not item.human["groundedness"] for item in items) / len(items)
    assert agreement["groundedness"] == pytest.approx(expected)  # 0.0 scores are fails, so only the fail labels match


def test_a_set_below_the_minimum_is_refused(tmp_path):
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    data["items"] = data["items"][:9]
    short = tmp_path / "short.json"
    short.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="at least 10"):
        load_calibration(short)
