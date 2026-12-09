"""Offline tests for shared eval harness, 10-question golden sets, and release gate exit codes 0/1/2/3."""

from pathlib import Path

from evals.dataset import load_cases
from evals.gate import EXIT_CODES, EXIT_COULD_NOT_RUN, evaluate_gate, main, run_gate_harness, verdict_for
from evals.scorecard import Scorecard
from evals.thresholds import GateConfig, GateThresholds

EVALS_DIR = Path(__file__).resolve().parents[2] / "evals"


def test_golden_datasets_have_ten_cases_each() -> None:
    doc_cases = load_cases(EVALS_DIR / "datasets" / "doc_rag_golden.json")
    asst_cases = load_cases(EVALS_DIR / "datasets" / "assistant_routing_golden.json")
    assert len(doc_cases) == 10
    assert sum(1 for c in doc_cases if c.should_refuse) == 2
    assert len(asst_cases) == 10


def test_offline_eval_gate_ships_with_exit_code_zero() -> None:
    cfg = GateConfig.model_validate_json((EVALS_DIR / "gate_config.json").read_text(encoding="utf-8"))
    scorecard = run_gate_harness(cfg, EVALS_DIR, offline=True)
    assert scorecard.cases == 20
    assert scorecard.accuracy == 1.0
    assert scorecard.refusal_accuracy == 1.0
    assert scorecard.grounded_rate == 1.0
    assert scorecard.judge_pass_rate == 1.0
    assert main(["--offline"]) == EXIT_CODES["SHIP"] == 0


def test_gate_exit_codes_0_1_2_3(tmp_path: Path) -> None:
    thresholds = GateThresholds()

    # 0 = SHIP
    ship = Scorecard(cases=20, accuracy=0.95, grounded_rate=0.95, judge_pass_rate=0.95, refusal_accuracy=1.0, by_suite={})
    assert verdict_for(evaluate_gate(ship, thresholds)) == "SHIP"

    # 1 = CONDITIONAL (severe accuracy drop)
    cond = Scorecard(cases=20, accuracy=0.70, grounded_rate=0.95, judge_pass_rate=0.95, refusal_accuracy=1.0, by_suite={})
    assert EXIT_CODES[verdict_for(evaluate_gate(cond, thresholds))] == 1

    # 3 = BLOCK (catastrophic refusal_accuracy miss)
    block = Scorecard(cases=20, accuracy=0.95, grounded_rate=0.95, judge_pass_rate=0.95, refusal_accuracy=0.5, by_suite={})
    assert EXIT_CODES[verdict_for(evaluate_gate(block, thresholds))] == 3

    # 2 = COULD_NOT_RUN (missing config path)
    missing = tmp_path / "missing.json"
    assert main(["--config", str(missing), "--offline"]) == EXIT_COULD_NOT_RUN == 2
