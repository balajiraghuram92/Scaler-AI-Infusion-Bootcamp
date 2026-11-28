"""P10. Validate-and-repair. A bad structured reply is sent back once with the parser's error. A second bad reply stops the loop.
The scripted model returns replies in order and records every prompt, so the repair is visible offline."""
import asyncio
import dataclasses
import json

from langchain_core.messages import AIMessage

from app.graph.extract import parse_claims
from app.graph.plan import make_plan_node, parse_plan
from app.graph.repair import MAX_REPAIRS, ask_structured
from tests.fakes import make_deps

BRIEF = "Partner file: NimbusPay holds final authorisation as a payment aggregator."
VALID_PLAN = json.dumps(
    {"checks": [{"id": "c1", "key": "licence_status", "description": "Does NimbusPay hold a licence today?", "asserted_value": "final authorisation"}]}
)


class SequenceLLM:
    """Returns the scripted replies in order. Records every prompt it receives."""

    def __init__(self, *replies: str) -> None:
        self._replies = list(replies)
        self.prompts: list[str] = []

    async def ainvoke(self, prompt: str) -> AIMessage:
        self.prompts.append(prompt)
        return AIMessage(content=self._replies.pop(0))


def test_a_bad_plan_is_repaired_once_and_the_error_is_sent_back():
    llm = SequenceLLM("Sure, here is the plan.", VALID_PLAN)
    parsed, tokens, error = asyncio.run(ask_structured(llm, "[PLAN] brief", parse_plan))
    assert parsed is not None and parsed.checks[0].key == "licence_status"
    assert error is None and len(tokens) == 2
    assert "failed validation" in llm.prompts[1] and "Sure, here is the plan." in llm.prompts[1]


def test_the_repair_keeps_the_marker_so_the_scripted_model_can_answer_it():
    llm = SequenceLLM("prose", VALID_PLAN)
    asyncio.run(ask_structured(llm, "[PLAN] brief", parse_plan))
    assert llm.prompts[1].startswith("[PLAN] brief")


def test_two_bad_replies_stop_the_loop_and_return_the_error():
    llm = SequenceLLM("prose", "more prose")
    parsed, tokens, error = asyncio.run(ask_structured(llm, "[PLAN] brief", parse_plan))
    assert parsed is None
    assert len(tokens) == MAX_REPAIRS + 1 == 2
    assert error.startswith("planner reply is not a valid plan")


def test_an_extraction_reply_is_repaired_the_same_way():
    llm = SequenceLLM("not json at all", '{"claims": []}')
    reply, tokens, error = asyncio.run(ask_structured(llm, "[EXTRACT] check=c1 url=x", parse_claims))
    assert reply.claims == [] and error is None and len(tokens) == 2


def test_the_planner_node_repairs_a_bad_reply_and_counts_both_calls():
    deps = dataclasses.replace(make_deps(), llm=SequenceLLM("prose", VALID_PLAN))
    update = asyncio.run(make_plan_node(deps)({"brief": BRIEF, "started_at": 0.0}))
    assert [check.key for check in update["checks"]] == ["licence_status"]
    assert len(update["tokens"]) == 2
    assert "plan_error" not in update
