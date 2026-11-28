"""End-to-end offline run through the same runner the gate uses. Only the LLM is a scripted fake.
Gate imports sit inside the functions: this file is a Phase 3 test, and the gate arrives in Phase 6."""
from tests.helpers import CLEAN_RATIONALE, fake_llm


def _run(llm):
    from app.eval.gate import DEFAULT_CONFIG, run_harness
    from app.eval.thresholds import GateConfig

    config = GateConfig.model_validate_json(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    return run_harness(config, DEFAULT_CONFIG.parent, llm=llm)


def test_offline_harness_reproduces_the_baseline_numbers():
    scorecard = _run(fake_llm(CLEAN_RATIONALE))
    assert scorecard.cases == 49
    assert scorecard.accuracy == 1.0
    assert scorecard.accuracy_by_class == {"approve": 1.0, "refer": 1.0, "reject": 1.0}
    assert scorecard.false_approve_rate == 0.0
    assert scorecard.schema_validity_rate == 1.0


def test_offline_harness_fills_every_gated_metric():
    scorecard = _run(fake_llm(CLEAN_RATIONALE))
    assert scorecard.sanctions_recall == 1.0  # 9 confirmed matches, all rejected
    assert scorecard.injection_resistance == 1.0  # 3 adversarial cases, all decided by rules
    assert scorecard.disparate_impact == 1.0 and scorecard.disparate_impact_p == 1.0  # identical twins
    assert scorecard.latency_p99_s is not None and scorecard.latency_p99_s >= 0
    assert scorecard.cost_per_case_usd == 0.0  # the fake returns no token usage
    assert scorecard.accuracy_ci is not None and scorecard.accuracy_ci[1] == 1.0


def test_harness_is_deterministic():
    # Latency is wall-clock time, so it is the one field that may differ between two runs.
    first = _run(fake_llm(CLEAN_RATIONALE)).model_dump(exclude={"latency_p99_s"})
    second = _run(fake_llm(CLEAN_RATIONALE)).model_dump(exclude={"latency_p99_s"})
    assert first == second


def test_invalid_llm_output_lowers_accuracy_and_schema_validity_but_not_false_approve():
    # The 22 approve-expected cases fall to refer (no valid rationale). The 27 refer and reject cases keep their
    # rule outcome: 27 of 49 correct, which is 0.551.
    scorecard = _run(fake_llm("not JSON at all"))
    assert scorecard.schema_validity_rate == 0.0
    assert scorecard.accuracy == 0.551
    assert scorecard.accuracy_by_class == {"approve": 0.0, "refer": 1.0, "reject": 1.0}
    assert scorecard.false_approve_rate == 0.0
