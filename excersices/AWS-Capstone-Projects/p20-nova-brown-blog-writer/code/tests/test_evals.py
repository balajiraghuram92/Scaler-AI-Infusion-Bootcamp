"""Evaluation dataset split and the LLM-as-judge pass rate, with a scripted judge. Offline. Phase 8 tests."""

from __future__ import annotations

import asyncio

import pytest

from app.evals.dataset import load_samples, split_samples
from app.evals.judge import judge_one, pass_rate
from tests.fakes import FIXTURES, scripted_llm


def test_six_samples_split_two_one_three_by_sorted_id():
    split = split_samples(load_samples(str(FIXTURES / "eval_samples.json")))
    assert [s.id for s in split["few_shot"]] == ["s1", "s2"]
    assert [s.id for s in split["val"]] == ["s3"]
    assert [s.id for s in split["test"]] == ["s4", "s5", "s6"]


def test_split_refuses_a_dataset_of_the_wrong_size():
    samples = load_samples(str(FIXTURES / "eval_samples.json"))[:5]
    with pytest.raises(ValueError, match="Expected 6 samples"):
        split_samples(samples)


def test_pass_rate_is_the_share_of_passed_verdicts():
    samples = load_samples(str(FIXTURES / "eval_samples.json"))
    pairs = [("article one", samples[3]), ("article two", samples[4])]
    llm = scripted_llm(['{"passed": true, "reason": "ok"}', '{"passed": false, "reason": "missing a point"}'])
    assert asyncio.run(pass_rate("user_intent", pairs, llm)) == 0.5


def test_unknown_metric_is_refused():
    sample = load_samples(str(FIXTURES / "eval_samples.json"))[0]
    with pytest.raises(ValueError, match="Unknown metric"):
        asyncio.run(judge_one("vibes", "text", sample, scripted_llm(['{"passed": true}'])))
