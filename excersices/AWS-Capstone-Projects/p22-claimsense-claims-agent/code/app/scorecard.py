"""Scorecard runner: the 20 labelled claims (data/claims_pack.json) through the claim graph with fakes, then the metrics.

Offline and free. Each claim gets its scripted coverage reply and a fixed token count (2,500 in, 300 out: the DESIGN.md
section 11 estimate), so core/prices.py prices it. Run from code/: python -m app.scorecard
"""

import argparse
import json
import sqlite3
import time
from decimal import Decimal
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage
from langgraph.checkpoint.sqlite import SqliteSaver

from app.core.prices import cost_inr
from app.domain.policy import load_policy
from app.graph.build import build_claim_graph
from app.graph.deps import Deps
from app.schemas import ClaimIn
from app.store import ClaimRepository
from evals.scorecard import scorecard, wrong_answers

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACK = ROOT / "data" / "claims_pack.json"
DEFAULT_POLICY = ROOT / "tests" / "fixtures" / "policy.json"
FIXED_INPUT_TOKENS, FIXED_OUTPUT_TOKENS = 2500, 300
OUTCOMES = ("approve", "escalate", "reject", "fraud")


class RecordingFake:
    """Scripted coverage reply for one claim. enquire_llm only calls invoke, so this stands in for the chat model."""

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.calls: list[tuple[int, int]] = []

    def invoke(self, messages: Any, *args: Any, **kwargs: Any) -> AIMessage:
        self.calls.append((FIXED_INPUT_TOKENS, FIXED_OUTPUT_TOKENS))
        usage = {"input_tokens": FIXED_INPUT_TOKENS, "output_tokens": FIXED_OUTPUT_TOKENS}
        return AIMessage(content=self.reply, usage_metadata={**usage, "total_tokens": sum(usage.values())})


class ScriptedReader:
    """Returns the scripted MotorFacts fields for each document id, as the production reader would."""

    def __init__(self, scripted: dict[str, dict[str, Any]]) -> None:
        self._scripted = scripted

    def read(self, doc: dict[str, Any]) -> dict[str, Any]:
        return dict(self._scripted[doc["doc_id"]])


def _seed_prior_claims(repo: ClaimRepository, item: dict[str, Any], user_id: str, policy_id: str) -> None:
    """Earlier claims by the same user on the same policy, so the repeat-claimant rule has history to count."""
    for prior in item["prior_claims"]:
        claim = {"policy_id": policy_id, "incident_date": prior["incident_date"]}
        repo.create(claim_id=prior["claim_id"], user_id=user_id, claim=claim)
        repo.update(prior["claim_id"], user_id, status="auto_approved")


def run_claim(item: dict[str, Any], repo: ClaimRepository, policies: Any, saver: SqliteSaver) -> dict[str, Any]:
    claim = ClaimIn.model_validate(item["claim"]).model_dump(mode="json")  # the same contract as POST /api/claims
    claim_id, user_id = item["claim_id"], item["user_id"]
    _seed_prior_claims(repo, item, user_id, claim["policy_id"])
    repo.create(claim_id=claim_id, user_id=user_id, claim=claim)
    fake = RecordingFake(json.dumps(item["scripted_coverage"]))
    deps = Deps(llm=fake, repo=repo, policies=policies, reader=ScriptedReader(item["reader"]))
    graph = build_claim_graph(deps, saver)
    config = {"configurable": {"thread_id": claim_id, "user_id": user_id}}
    started, error, state = time.perf_counter(), None, {}
    try:
        graph.invoke({"claim_id": claim_id, "claim": claim}, config)
        state = graph.get_state(config).values
    except Exception as exc:  # recorded as a failed claim; the run keeps going, as the API answers 503 per claim
        error = type(exc).__name__
    expected = item["expected"]
    tokens_in = sum(call[0] for call in fake.calls)
    tokens_out = sum(call[1] for call in fake.calls)
    return {
        "claim_id": claim_id,
        "outcome": item["outcome"],
        "expected_route": expected["route"],
        "got_route": state.get("queue"),
        "expected_recommendation": expected["recommendation"],
        "got_recommendation": state.get("ai_recommendation"),
        "is_fraud": expected["is_fraud"],
        "flagged_siu": state.get("queue") == "SIU_INVESTIGATION",
        "expected_payable": Decimal(expected["payable"]) if expected["payable"] is not None else None,
        "got_payable": Decimal(state["payable"]) if "payable" in state else None,
        "cost_inr": cost_inr(tokens_in, tokens_out),
        "seconds": time.perf_counter() - started,
        "error": error,
    }


def run_pack(pack_path: Path = DEFAULT_PACK, policy_path: Path = DEFAULT_POLICY) -> list[dict[str, Any]]:
    items = json.loads(pack_path.read_text(encoding="utf-8"))["claims"]
    policies = load_policy(policy_path)
    repo = ClaimRepository(":memory:")
    saver = SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    return [run_claim(item, repo, policies, saver) for item in items]


def by_outcome(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per label group: a claim is right when both its route and its recommendation match the label."""
    report = {}
    for name in OUTCOMES:
        group = [row for row in rows if row["outcome"] == name]
        right = sum(
            row["got_route"] == row["expected_route"] and row["got_recommendation"] == row["expected_recommendation"]
            for row in group
        )
        report[name] = {"claims": len(group), "right": right, "accuracy": round(100 * right / len(group), 1) if group else None}
    return report


def render(card: dict[str, Any], groups: dict[str, dict[str, Any]], misses: list[str]) -> str:
    lines = [f"Claims: {card['claims']} (labelled pack, fakes only)"]
    for key in ("route_accuracy", "recommendation_accuracy", "fraud_precision", "fraud_recall", "payable_accuracy",
                "straight_through_rate"):
        lines.append(f"{key.replace('_', ' ').capitalize()}: {card[key]}%")
    lines.append(f"Cost per claim: Rs. {card['avg_cost_inr']} (average over all claims)")
    lines.append(f"Latency per claim: {card['avg_latency_s']} s on fakes (not a live measurement)")
    lines.append("Accuracy per outcome:")
    for name, group in groups.items():
        lines.append(f"  {name:<9} {group['right']}/{group['claims']}  {group['accuracy']}%")
    lines.append(f"Wrong answers: {', '.join(misses) if misses else 'none'}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the labelled claims through the graph and print the scorecard.")
    parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    args = parser.parse_args(argv)
    rows = run_pack(args.pack, args.policy)
    print(render(scorecard(rows), by_outcome(rows), wrong_answers(rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
