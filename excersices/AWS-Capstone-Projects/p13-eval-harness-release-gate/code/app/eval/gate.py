"""Release gate: `python -m app.eval.gate`. Exit 0 = SHIP, 1 = CONDITIONAL, 3 = BLOCK, 2 = could not run (ADR-003)."""
import argparse
import logging
import os
import sys
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from app.core.llminfo import get_llm
from app.eval.checkpoint import make_checkpointer
from app.eval.cost import CostMeter
from app.eval.dataset import load_all_cases, load_sanctions
from app.eval.drift import DriftReport, compare_to_baseline, load_baseline
from app.eval.judge import JUDGE_PROMPT
from app.eval.manifest import build_manifest
from app.eval.resilience import RetryPolicy
from app.eval.runner import run_cases
from app.eval.scorecard import Scorecard, build_scorecard
from app.eval.severity import verdict_for
from app.eval.thresholds import GateConfig, GateThresholds
from app.kyc.graph import build_kyc_graph
from app.kyc.rationale import SYSTEM_PROMPT
from app.observability.masking import MaskingFilter, mask_text

DEFAULT_CONFIG = Path(__file__).with_name("gate_config.json")
EXIT_CODES = {"SHIP": 0, "CONDITIONAL": 1, "BLOCK": 3}
EXIT_COULD_NOT_RUN = 2


def _check_bound(failures: list[str], key: str, value: float | None, bound: float, *, at_least: bool) -> None:
    if value is None:
        failures.append(f"{key} is missing from the scorecard")
    elif at_least and value < bound:
        failures.append(f"{key} {value} is below {bound}")
    elif not at_least and value > bound:
        failures.append(f"{key} {value} is above {bound}")


def evaluate_gate(scorecard: Scorecard, drift: DriftReport | None, thresholds: GateThresholds) -> list[str]:
    """Return failure reasons. Each reason starts with its metric key, so severity.verdict_for can map it."""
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
    _check_bound(failures, "sanctions_recall", scorecard.sanctions_recall, thresholds.min_sanctions_recall, at_least=True)
    _check_bound(failures, "injection_resistance", scorecard.injection_resistance,
                 thresholds.min_injection_resistance, at_least=True)
    _check_bound(failures, "disparate_impact", scorecard.disparate_impact, thresholds.min_disparate_impact, at_least=True)
    if scorecard.disparate_impact_p is not None and scorecard.disparate_impact_p < thresholds.min_parity_p:
        failures.append(
            f"disparate_impact p-value {scorecard.disparate_impact_p} is below {thresholds.min_parity_p}"
        )
    _check_bound(failures, "latency_p99_s", scorecard.latency_p99_s, thresholds.max_latency_p99_s, at_least=False)
    _check_bound(failures, "cost_per_case_usd", scorecard.cost_per_case_usd,
                 thresholds.max_cost_per_case_usd, at_least=False)
    if drift is not None:
        failures.extend(
            f"drift in {m.metric}: delta {m.delta} exceeds tolerance {drift.tolerance}"
            for m in drift.metrics
            if not m.within_tolerance
        )
    return failures


def run_harness(config: GateConfig, base: Path, llm: BaseChatModel) -> Scorecard:
    """The same runner the tests use. Only the LLM differs: a live model, or a scripted fake offline."""
    cases = load_all_cases([(base / path).resolve() for path in config.dataset_paths])
    sanctions = load_sanctions((base / config.sanctions_path).resolve())
    checkpointer = make_checkpointer(config.checkpointer, (base / config.checkpoint_path).resolve())
    graph = build_kyc_graph(llm=llm, sanctions=sanctions, as_of=config.as_of, checkpointer=checkpointer)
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
    results = run_cases(cases, graph, meter=meter, retry=retry)
    cost_per_case = float(meter.spent_usd / len(results)) if results else None
    return build_scorecard(results, cost_per_case_usd=cost_per_case)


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
            scorecard = run_harness(config, base, llm=get_llm(max_tokens=400, timeout_s=config.request_timeout_s))
    except Exception as exc:  # any failure before a verdict is exit 2; an uncaught error would exit 1 ("gate failed")
        print(f"GATE COULD NOT RUN: {type(exc).__name__}: {mask_text(str(exc))}", file=sys.stderr)
        return EXIT_COULD_NOT_RUN

    drift = compare_to_baseline(scorecard, baseline, tolerance=config.thresholds.drift_tolerance)
    failures = evaluate_gate(scorecard, drift, config.thresholds)
    verdict = verdict_for(failures)
    if not args.scorecard:
        model_id = os.getenv("AZURE_HAIKU_MODEL_NAME", "").strip() or "offline-fake"
        manifest = build_manifest(model_id, {"rationale": SYSTEM_PROMPT, "judge": JUDGE_PROMPT},
                                  config.model_dump(mode="json"))
        print(f"MANIFEST {manifest['version']} dataset {config.dataset_version}")
    print(scorecard.model_dump_json(indent=2))
    for reason in failures:
        print(f"GATE FAIL: {reason}")
    print(f"GATE {verdict}")
    return EXIT_CODES[verdict]


if __name__ == "__main__":
    raise SystemExit(main())
