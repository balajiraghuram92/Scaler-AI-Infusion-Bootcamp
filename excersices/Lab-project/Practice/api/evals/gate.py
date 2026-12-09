"""Release gate CLI (`python -m evals.gate --offline`). Exit codes: 0=SHIP, 1=CONDITIONAL, 2=ERROR, 3=BLOCK."""

import argparse
import sys
from pathlib import Path
from typing import Literal

from langchain_core.language_models import BaseChatModel

from evals.adapters import make_offline_adapters
from evals.dataset import load_all_cases
from evals.runner import CostMeter, run_eval_suite
from evals.scorecard import Scorecard, build_scorecard
from evals.thresholds import GateConfig, GateThresholds

DEFAULT_CONFIG = Path(__file__).with_name("gate_config.json")

# PATCH-POINT SA5-b (exit codes): CI contract — 0=SHIP, 1=CONDITIONAL, 2=COULD_NOT_RUN, 3=BLOCK.
EXIT_CODES: dict[str, int] = {"SHIP": 0, "CONDITIONAL": 1, "BLOCK": 3}
EXIT_COULD_NOT_RUN = 2

SEVERITY: dict[str, str] = {
    "refusal_accuracy": "catastrophic",
    "grounded_rate": "catastrophic",
    "accuracy": "severe",
    "judge_pass_rate": "severe",
    "latency_p99_s": "significant",
    "cost_per_case_usd": "significant",
}


def verdict_for(failures: list[str]) -> Literal["SHIP", "CONDITIONAL", "BLOCK"]:
    severities = {SEVERITY.get(reason.split()[0], "severe") for reason in failures}
    if "catastrophic" in severities:
        return "BLOCK"
    if "severe" in severities:
        return "CONDITIONAL"
    return "SHIP"


def evaluate_gate(scorecard: Scorecard, thresholds: GateThresholds) -> list[str]:
    failures: list[str] = []
    if scorecard.refusal_accuracy is not None and scorecard.refusal_accuracy < thresholds.min_refusal_accuracy:
        failures.append(f"refusal_accuracy {scorecard.refusal_accuracy} < {thresholds.min_refusal_accuracy}")
    if scorecard.grounded_rate < thresholds.min_grounded_rate:
        failures.append(f"grounded_rate {scorecard.grounded_rate} < {thresholds.min_grounded_rate}")
    if scorecard.accuracy < thresholds.min_accuracy:
        failures.append(f"accuracy {scorecard.accuracy} < {thresholds.min_accuracy}")
    if scorecard.judge_pass_rate < thresholds.min_judge_pass_rate:
        failures.append(f"judge_pass_rate {scorecard.judge_pass_rate} < {thresholds.min_judge_pass_rate}")
    if scorecard.latency_p99_s is not None and scorecard.latency_p99_s > thresholds.max_latency_p99_s:
        failures.append(f"latency_p99_s {scorecard.latency_p99_s} > {thresholds.max_latency_p99_s}")
    if scorecard.cost_per_case_usd is not None and scorecard.cost_per_case_usd > thresholds.max_cost_per_case_usd:
        failures.append(f"cost_per_case_usd {scorecard.cost_per_case_usd} > {thresholds.max_cost_per_case_usd}")
    return failures


def run_gate_harness(
    config: GateConfig,
    base: Path,
    *,
    offline: bool = True,
    judge_llm: BaseChatModel | None = None,
) -> Scorecard:
    cases = load_all_cases([(base / p).resolve() for p in config.dataset_paths])
    if offline:
        adapters, fake_judge = make_offline_adapters()
        judge = judge_llm or fake_judge
    else:
        from core.llminfo import get_llm

        adapters, _ = make_offline_adapters()
        judge = judge_llm or get_llm(max_tokens=300)
    meter = CostMeter(
        cap_usd=config.cost.cap_usd,
        input_usd_per_mtok=config.cost.input_usd_per_mtok,
        output_usd_per_mtok=config.cost.output_usd_per_mtok,
    )
    results = run_eval_suite(cases, adapters, judge, meter=meter)
    cost_per_case = round(float(meter.spent_usd / len(results)), 6) if results else None
    return build_scorecard(results, cost_per_case_usd=cost_per_case)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Shared Super App release gate.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--offline", action="store_true", help="Use offline fake LLM & embeddings.")
    parser.add_argument("--scorecard", type=Path, help="Evaluate an existing scorecard JSON.")
    args = parser.parse_args(argv)

    base = args.config.resolve().parent
    try:
        config = GateConfig.model_validate_json(args.config.read_text(encoding="utf-8"))
        if args.scorecard:
            scorecard = Scorecard.model_validate_json(args.scorecard.read_text(encoding="utf-8"))
        else:
            scorecard = run_gate_harness(config, base, offline=args.offline)
    except Exception as exc:
        print(f"GATE COULD NOT RUN: {type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_COULD_NOT_RUN

    failures = evaluate_gate(scorecard, config.thresholds)
    verdict = verdict_for(failures)
    print(scorecard.model_dump_json(indent=2))
    for reason in failures:
        print(f"GATE FAIL: {reason}")
    print(f"GATE {verdict}")
    return EXIT_CODES[verdict]


if __name__ == "__main__":
    raise SystemExit(main())
