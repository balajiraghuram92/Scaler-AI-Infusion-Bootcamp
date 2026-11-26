"""Command line for live runs against the configured LLM. Offline tests never import this module.

  python -m app.cli committee --case IC-04 --actor analyst-01
  python -m app.cli claim --claim C-1002 --actor adjuster-07 --review uphold
"""

import argparse
import json
from pathlib import Path
from typing import Any

from langgraph.types import Command

from app.claims.data import load_claims, load_policy
from app.claims.graph import build_claims_graph, start_claim
from app.claims.store import HumanQueue, Ledger
from app.committee.data import load_cases, load_companies
from app.committee.graph import build_committee_graph, run_committee
from app.core.llminfo import get_llm

CODE_DIR = Path(__file__).resolve().parents[1]
FIXTURES = CODE_DIR / "tests" / "fixtures"
RUNS = CODE_DIR / "runs"  # written at runtime; not committed


def committee(case_id: str, actor: str) -> None:
    llm = get_llm(max_tokens=600)
    companies = load_companies(FIXTURES / "companies.json")
    case = next(c for c in load_cases(FIXTURES / "committee_cases.json") if c.case_id == case_id)
    graph = build_committee_graph(llm, companies, RUNS / "records", model_name=str(getattr(llm, "model", "?")))
    state = run_committee(graph, case.case_id, case.company_id, str(case.position_pct), actor)
    print(json.dumps({"final_decision": state["record"]["final_decision"],
                      "record_path": state["record_path"]}, indent=2))


def claim(claim_id: str, actor: str, review: str | None) -> None:
    llm = get_llm()
    policy = load_policy(FIXTURES / "policy.json")
    row = next(r for r in load_claims(FIXTURES / "claims.json") if r["claim_id"] == claim_id)
    graph = build_claims_graph(llm, policy, Ledger(RUNS / "ledger"), HumanQueue(RUNS / "queue"))
    config = start_claim(graph, row, actor)
    snapshot = graph.get_state(config)
    if snapshot.next == ("human_approval",) and review:  # stands in for a reviewer in the CLI only
        graph.invoke(Command(resume={"action": review, "payload_hash": snapshot.values["proposal"]["hash"]}), config)
        snapshot = graph.get_state(config)
    values: dict[str, Any] = snapshot.values
    print(json.dumps({
        "paused_at": list(snapshot.next),
        "status": values.get("status"),
        "outcome": values.get("outcome"),
        "escalation": values.get("escalation"),
    }, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the committee or the claims pipeline live.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("committee", help="run one committee case")
    c.add_argument("--case", required=True)
    c.add_argument("--actor", default="analyst-01")
    k = sub.add_parser("claim", help="run one claim")
    k.add_argument("--claim", required=True)
    k.add_argument("--actor", default="adjuster-07")
    k.add_argument("--review", choices=["uphold", "overturn"], help="answer the approval pause in this process")
    args = parser.parse_args()
    if args.cmd == "committee":
        committee(args.case, args.actor)
    else:
        claim(args.claim, args.actor, args.review)


if __name__ == "__main__":
    main()
