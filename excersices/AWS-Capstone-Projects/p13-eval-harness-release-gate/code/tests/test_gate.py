"""Release-gate exit logic with scripted scorecards. Exit 0 = pass, 1 = gate failed, 2 = could not run."""
import json
from pathlib import Path

from app.eval.drift import compare_to_baseline
from app.eval.gate import DEFAULT_CONFIG, evaluate_gate, main
from app.eval.scorecard import Scorecard
from app.eval.thresholds import GateThresholds
from tests.helpers import CLEAN_RATIONALE, FIXTURES, WrappedFake, fake_llm

THRESHOLDS = GateThresholds(
    max_false_approve_rate=0.0,
    min_schema_validity_rate=0.95,
    min_accuracy=0.9,
    drift_tolerance=0.05,
)


def scripted(**overrides) -> dict:
    card = {
        "cases": 30,
        "accuracy": 1.0,
        "accuracy_by_class": {"approve": 1.0, "refer": 1.0, "reject": 1.0},
        "false_approve_rate": 0.0,
        "schema_validity_rate": 1.0,
    }
    card.update(overrides)
    return card


def write_scorecard(tmp_path: Path, card: dict) -> Path:
    path = tmp_path / "scorecard.json"
    path.write_text(json.dumps(card), encoding="utf-8")
    return path


def test_good_scorecard_has_no_gate_failures():
    current = Scorecard.model_validate(scripted())
    drift = compare_to_baseline(current, Scorecard.model_validate(scripted()), tolerance=0.05)
    assert evaluate_gate(current, drift, THRESHOLDS) == []


def test_false_approve_above_threshold_fails():
    current = Scorecard.model_validate(scripted(false_approve_rate=round(1 / 18, 4)))
    failures = evaluate_gate(current, None, THRESHOLDS)
    assert any("false_approve_rate" in reason for reason in failures)


def test_schema_validity_below_minimum_fails():
    current = Scorecard.model_validate(scripted(schema_validity_rate=0.8))
    assert any("schema_validity_rate" in reason for reason in evaluate_gate(current, None, THRESHOLDS))


def test_main_exits_0_on_a_good_scorecard(tmp_path):
    assert main(["--scorecard", str(write_scorecard(tmp_path, scripted()))]) == 0


def test_main_exits_1_on_a_false_approve(tmp_path):
    path = write_scorecard(tmp_path, scripted(false_approve_rate=0.0556))
    assert main(["--scorecard", str(path)]) == 1


def test_main_exits_1_on_drift_alone(tmp_path):
    # Accuracy 0.92 clears the 0.90 floor but moves 0.08 from the baseline, which is over the 0.05 tolerance.
    path = write_scorecard(tmp_path, scripted(accuracy=0.92))
    assert main(["--scorecard", str(path)]) == 1


def test_main_exits_2_when_the_config_is_missing(tmp_path):
    assert main(["--config", str(tmp_path / "missing.json")]) == 2


def test_main_exits_2_on_a_scorecard_that_is_not_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("not json", encoding="utf-8")
    assert main(["--scorecard", str(path)]) == 2


def test_main_exits_2_when_llm_settings_are_missing(monkeypatch):
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_API_KEY", "AZURE_HAIKU_MODEL_NAME"):
        monkeypatch.delenv(name, raising=False)
    assert main([]) == 2


def write_config(tmp_path: Path, *, cap: str = "1.00", baseline: Path | None = None) -> Path:
    """A copy of the shipped config with absolute fixture paths, so one test can change one setting."""
    data = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    data["cost"]["cap_usd"] = cap
    data["dataset_path"] = str(FIXTURES / "kyc_cases.json")
    data["sanctions_path"] = str(FIXTURES / "sanctions_fictional.json")
    data["baseline_path"] = str(baseline or DEFAULT_CONFIG.parent / "baseline_scorecard.json")
    path = tmp_path / "gate_config.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class ExplodingLLM:
    """Fails with an error the runner does not retry, as a provider SDK error would."""

    def invoke(self, messages):
        raise RuntimeError("provider rejected the request")


def test_main_exits_0_when_the_offline_harness_matches_the_baseline(monkeypatch):
    monkeypatch.setattr("app.eval.gate.get_llm", lambda max_tokens=400: fake_llm(CLEAN_RATIONALE))
    assert main([]) == 0


def test_main_exits_2_when_the_baseline_is_missing(tmp_path):
    config = write_config(tmp_path, baseline=tmp_path / "no_such_baseline.json")
    assert main(["--config", str(config)]) == 2


def test_main_exits_2_when_the_cost_cap_is_exceeded(monkeypatch, tmp_path):
    usage = {"input_tokens": 1000, "output_tokens": 100, "total_tokens": 1100}  # 0.0015 USD per case
    monkeypatch.setattr(
        "app.eval.gate.get_llm",
        lambda max_tokens=400: WrappedFake(fake_llm(CLEAN_RATIONALE), usage=usage),
    )
    assert main(["--config", str(write_config(tmp_path, cap="0.001"))]) == 2


def test_main_exits_2_on_an_llm_error_that_is_not_retried(monkeypatch):
    monkeypatch.setattr("app.eval.gate.get_llm", lambda max_tokens=400: ExplodingLLM())
    assert main([]) == 2
