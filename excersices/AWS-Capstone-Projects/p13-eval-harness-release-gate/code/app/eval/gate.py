"""Release gate: `python -m app.eval.gate`. Exit 0 = pass, 1 = gate failed, 2 = could not run."""
import argparse
import logging
import sys
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.memory import MemorySaver

from app.core.llminfo import get_llm
from app.eval.cost import CostMeter
from app.eval.dataset import load_cases, load_sanctions
from app.eval.drift import DriftReport, compare_to_baseline, load_baseline
from app.eval.resilience import RetryPolicy
from app.eval.runner import run_cases
from app.eval.scorecard import Scorecard, build_scorecard
from app.eval.thresholds import GateConfig, GateThresholds
from app.kyc.graph import build_kyc_graph
from app.observability.masking import MaskingFilter, mask_text

DEFAULT_CONFIG = Path(__file__).with_name("gate_config.json")


def evaluate_gate(scorecard: Scorecard, drift: DriftReport | None, thresholds: GateThresholds) -> list[str]:
    """Return failure reasons. An empty list means the gate passes."""
    failures: list[str] = []
    if scorecard.false_approve_rate > thresholds.max_false_approve_rate:
        failures.append(
            f"false_approve_rate {scorecard.false_approve_rate} is above {thresholds.max_false_approve_rate}"
        )
    if scorecard.schema_validity_rate < thresholds.min_schema_validity_rate:
        failures.append(
            f"schema_validity_rate {scorecard.schema_validity_rate} is below {thresholds.min_schema_validity_rate}"
        )
    if scorecard.accuracy < thresholds.min_accuracy:
        failures.append(f"accuracy {scorecard.accuracy} is below {thresholds.min_accuracy}")
    if drift is not None:
        failures.extend(
            f"drift in {m.metric}: delta {m.delta} exceeds tolerance {drift.tolerance}"
            for m in drift.metrics
            if not m.within_tolerance
        )
    return failures


def run_harness(config: GateConfig, base: Path, llm: BaseChatModel) -> Scorecard:
    """The same runner the tests use. Only the LLM differs: a live model, or a scripted fake offline."""
    cases = load_cases((base / config.dataset_path).resolve())
    sanctions = load_sanctions((base / config.sanctions_path).resolve())
    graph = build_kyc_graph(llm=llm, sanctions=sanctions, as_of=config.as_of, checkpointer=MemorySaver())
    meter = CostMeter(
        cap_usd=config.cost.cap_usd,
        input_usd_per_mtok=config.cost.input_usd_per_mtok,
        output_usd_per_mtok=config.cost.output_usd_per_mtok,
    )
    retry = RetryPolicy(
        max_attempts=config.max_attempts,
        base_delay_s=config.base_delay_s,
        max_delay_s=config.max_delay_s,
    )
    return build_scorecard(run_cases(cases, graph, meter=meter, retry=retry))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Release gate for the KYC agent eval harness.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--scorecard", type=Path, help="Gate this scorecard JSON instead of running the harness.")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO)
    for handler in logging.getLogger().handlers:
        handler.addFilter(MaskingFilter())

    base = args.config.resolve().parent
    try:
        config = GateConfig.model_validate_json(args.config.read_text(encoding="utf-8"))
        baseline = load_baseline((base / config.baseline_path).resolve())
        if args.scorecard:
            scorecard = Scorecard.model_validate_json(args.scorecard.read_text(encoding="utf-8"))
        else:
            scorecard = run_harness(config, base, llm=get_llm(max_tokens=400))
    except Exception as exc:  # any failure before a verdict is exit 2; an uncaught error would exit 1 ("gate failed")
        print(f"GATE COULD NOT RUN: {type(exc).__name__}: {mask_text(str(exc))}", file=sys.stderr)
        return 2

    drift = compare_to_baseline(scorecard, baseline, tolerance=config.thresholds.drift_tolerance)
    failures = evaluate_gate(scorecard, drift, config.thresholds)
    print(scorecard.model_dump_json(indent=2))
    for reason in failures:
        print(f"GATE FAIL: {reason}")
    print("GATE FAILED" if failures else "GATE PASSED")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
