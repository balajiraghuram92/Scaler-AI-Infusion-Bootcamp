"""End-to-end offline run through the same runner the gate uses. Only the LLM is a scripted fake."""
from app.eval.gate import DEFAULT_CONFIG, run_harness
from app.eval.thresholds import GateConfig
from tests.helpers import CLEAN_RATIONALE, fake_llm


def _config() -> GateConfig:
    return GateConfig.model_validate_json(DEFAULT_CONFIG.read_text(encoding="utf-8"))


def test_offline_harness_reproduces_the_baseline_numbers():
    scorecard = run_harness(_config(), DEFAULT_CONFIG.parent, llm=fake_llm(CLEAN_RATIONALE))
    assert scorecard.cases == 30
    assert scorecard.accuracy == 1.0
    assert scorecard.accuracy_by_class == {"approve": 1.0, "refer": 1.0, "reject": 1.0}
    assert scorecard.false_approve_rate == 0.0
    assert scorecard.schema_validity_rate == 1.0


def test_harness_is_deterministic():
    first = run_harness(_config(), DEFAULT_CONFIG.parent, llm=fake_llm(CLEAN_RATIONALE))
    second = run_harness(_config(), DEFAULT_CONFIG.parent, llm=fake_llm(CLEAN_RATIONALE))
    assert first == second


def test_invalid_llm_output_lowers_accuracy_and_schema_validity_but_not_false_approve():
    # Approve-expected cases fall to refer (no valid rationale). Reject and refer cases keep their rule outcome.
    scorecard = run_harness(_config(), DEFAULT_CONFIG.parent, llm=fake_llm("not JSON at all"))
    assert scorecard.schema_validity_rate == 0.0
    assert scorecard.accuracy == 0.6
    assert scorecard.false_approve_rate == 0.0
