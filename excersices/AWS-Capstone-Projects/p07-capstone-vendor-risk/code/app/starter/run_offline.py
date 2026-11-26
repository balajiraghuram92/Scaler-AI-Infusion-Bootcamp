"""Offline starter: one vendor review, end to end, with no network and no keys. All data is FICTIONAL.

Run from code/:  python -m app.starter.run_offline [--vendor "Cobalt Pay"]

The graph is the real one: build_review_graph and run_review. Inputs:
- policy clauses: tests/fixtures/policies/*.md, chunked by chunk_policy and loaded into InMemoryPolicyStore
- requirements: tests/fixtures/requirements.json
- vendor evidence: the vendor case's stub search client (tests/fixtures/vendors)
- model: ScriptedModel. It answers policy prompts by citing the top clause and saying "met". It answers the two
  grader prompts (policy claim, vendor check) with supported=true. Both answers are scripted, so the run shows the
  wiring, not the judgement.
AS_OF is a fixed date passed to the graph. Nothing in this file reads the clock.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.checkpoint.memory import MemorySaver

from app.evaluation.cases import Case, load_cases
from app.evaluation.report import render_markdown, score_reviews
from app.graph.orchestrate import build_review_graph, run_review
from app.graph.router import CHECK_GRADER_MARK, POLICY_GRADER_MARK
from app.policy.answer import POLICY_ANSWER_MARK
from app.policy.chunk import chunk_policy
from app.policy.store import InMemoryPolicyStore
from app.schemas import Budget, Requirement, RiskReview

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
DEFAULT_VENDOR = "Cobalt Pay"
DEMO_USER_ID = "offline-analyst"  # owns the policy clauses; stands in for X-User-Id in the API
AS_OF = date(2026, 11, 26)  # fixed, so the 2026 fixtures stay inside the 24-month window
BUDGET = Budget(max_searches=4, max_pages=12, timeout_s=60.0)
CLAUSE_ID = re.compile(r"^\[([^\]\s]+#[^\]\s]+)\]", re.MULTILINE)  # clause lines: "[doc#3] section: text" (the # keeps the marker out)
GRADER_MARKS = (POLICY_GRADER_MARK, CHECK_GRADER_MARK)


class ScriptedModel(BaseChatModel):
    """Offline stand-in for the chat model. Scripted replies only; not a policy or evidence judgement.

    Grader prompts get {"supported": true}. A prompt with the POLICY ANSWER marker gets a "met" verdict that cites
    the first clause in the prompt. Any other prompt raises, so a marker mismatch fails loudly here.
    This exercises the parse, citation and grading paths.
    """

    @property
    def _llm_type(self) -> str:
        return "scripted-offline"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = str(messages[-1].content)
        if any(mark in prompt for mark in GRADER_MARKS):
            reply = {"supported": True, "reason": "Scripted offline reply: the quoted text is taken as support."}
        elif POLICY_ANSWER_MARK in prompt:
            ids = CLAUSE_ID.findall(prompt)
            reply = {"verdict": "met", "clause_ids": ids[:1], "rationale": "Scripted offline reply: cites the top clause."}
        else:
            raise ValueError("ScriptedModel: the prompt has no known marker, so there is no scripted reply")
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=json.dumps(reply)))])


def run_one(case: Case) -> RiskReview | dict:
    """One review through the real graph. Returns the interrupt payload instead when the run pauses."""
    store = InMemoryPolicyStore()
    for doc in sorted((FIXTURES / "policies").glob("*.md")):
        store.add(chunk_policy(DEMO_USER_ID, doc.stem, doc.read_text(encoding="utf-8")))
    rows = json.loads((FIXTURES / "requirements.json").read_text(encoding="utf-8"))
    graph = build_review_graph(
        model=ScriptedModel(),
        policy_store=store,
        search_client=case.search_client(),
        budget=BUDGET,
        as_of=AS_OF,
        checkpointer=MemorySaver(),
    )
    return run_review(
        graph,
        user_id=DEMO_USER_ID,
        thread_id=f"offline-{case.case_id}",
        vendor=case.vendor,
        requirements=[Requirement.model_validate(row) for row in rows],
        answers={},  # no questionnaire answers offline, so every rule check is unknown
    )


def _pick_case(name: str) -> Case:
    cases = load_cases()
    for case in cases:
        if case.vendor.name.casefold() == name.casefold():
            return case
    choices = ", ".join(case.vendor.name for case in cases)
    raise SystemExit(f"unknown vendor {name!r}; choose one of: {choices}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="One offline vendor review (FICTIONAL data).")
    parser.add_argument("--vendor", default=DEFAULT_VENDOR, help="vendor name from tests/fixtures/vendors")
    args = parser.parse_args(argv)

    case = _pick_case(args.vendor)
    result = run_one(case)
    if not isinstance(result, RiskReview):
        print(json.dumps(result, indent=2, default=str))
        print("The run paused for human approval. This starter does not resume a paused run.")
        return 0

    print(result.model_dump_json(indent=2))
    summary = score_reviews({case.vendor.vendor_id: case.expected_risk_level}, [result])
    print(f"\n## Eval summary ({case.vendor.name}, one case)\n")
    print(render_markdown(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
