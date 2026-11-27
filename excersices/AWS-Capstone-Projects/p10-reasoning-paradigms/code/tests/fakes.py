"""Scripted fakes. Each reply is fixed, so the number of LLM calls a paradigm makes is exact."""

import json
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatResult

from app.core.schemas import AnswerKey

ACCEPT = json.dumps({"verdict": "accept", "problems": ""})
REVISE = json.dumps({"verdict": "revise", "problems": "ranking is not sorted by surprise"})

EXPECTED_CALLS = {
    "direct": 1,
    "chain_of_thought": 1,
    "self_refine": 2,
    "self_consistency": 5,
    "react": 11,
    "critic": 1,
    "reflexion": 1,
    "tree_of_thoughts": 5,
    "plan_execute": 7,
}
# Hand-checked surprise % for the fixture (see tests/test_tools.py EXPECTED_SURPRISE). Kept here so fakes never import app code.
SURPRISE = {"QBRX": "8.00", "ZHLF": "5.00", "TQNL": "-2.00", "MRDK": "-2.00", "KSTQ": "-8.00"}


class ProviderDown(BaseChatModel):
    """Test double for a provider that times out or refuses. Every call raises."""

    @property
    def _llm_type(self) -> str:
        return "provider-down-test-double"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        raise RuntimeError("provider is down (test double)")


def scripted(replies: list[str]) -> GenericFakeChatModel:
    return GenericFakeChatModel(messages=iter([AIMessage(content=text) for text in replies]))


def key_ids(key: AnswerKey) -> list[str]:
    return [cid for group in key.ranking for cid in group]


def answer_json(ranking: list[str], calls: dict[str, str]) -> str:
    return json.dumps({"ranking": ranking, "calls": calls})


def perfect_answer(key: AnswerKey) -> str:
    return answer_json(key_ids(key), dict(key.calls))


def wrong_answer(key: AnswerKey) -> str:
    """Valid JSON with the ranking reversed, so it breaks the surprise order and every check fails it."""
    return answer_json(list(reversed(key_ids(key))), dict(key.calls))


def react_script(ids: list[str], perfect: str) -> list[str]:
    turns: list[str] = []
    for cid in ids:
        turns.append(
            json.dumps(
                {"thought": f"look up {cid}", "action": "lookup_company", "action_input": {"company_id": cid}}
            )
        )
        turns.append(
            json.dumps(
                {"thought": f"surprise for {cid}", "action": "surprise_pct", "action_input": {"company_id": cid}}
            )
        )
    turns.append(json.dumps({"thought": "all five checked", "final": json.loads(perfect)}))
    return turns


def tot_script(key: AnswerKey) -> list[str]:
    return [
        json.dumps({"thoughts": ["surprise first", "guidance first", "edge cases first"]}),
        json.dumps({"scores": [1, 9, 9]}),  # the beam keeps options 1 and 2
        wrong_answer(key),  # expansion of option 1
        perfect_answer(key),  # expansion of option 2
        json.dumps({"scores": [1, 9]}),  # the perfect leaf wins
    ]


def plan_script(key: AnswerKey, plan_reply: str | None = None) -> list[str]:
    ids = key_ids(key)
    plan = plan_reply or json.dumps({"steps": [{"company_id": cid, "goal": "assess"} for cid in ids]})
    notes = [json.dumps({"company_id": cid, "call": key.calls[cid]}) for cid in ids]
    return [plan, *notes, perfect_answer(key)]


def claimed_answer(key: AnswerKey, surprise: dict[str, str] | None = None) -> str:
    """A draft that also claims each company's surprise %, as the CRITIC paradigm asks for."""
    return json.dumps(
        {"ranking": key_ids(key), "calls": dict(key.calls), "surprise_pct": surprise or SURPRISE}
    )


def script_for(name: str, key: AnswerKey) -> list[str]:
    """The shortest script that reaches the key for each paradigm."""
    perfect = perfect_answer(key)
    if name in ("direct", "reflexion"):
        return [perfect]
    if name == "chain_of_thought":
        return [f"Surprise % per company is worked out above. FINAL: {perfect}"]
    if name == "self_refine":
        return [perfect, ACCEPT]
    if name == "self_consistency":
        return [perfect] * 5  # five samples, all agree
    if name == "critic":
        return [claimed_answer(key)]  # claims match the source, so the check is clean on the first draft
    if name == "react":
        return react_script(key_ids(key), perfect)
    if name == "tree_of_thoughts":
        return tot_script(key)
    if name == "plan_execute":
        return plan_script(key)
    raise KeyError(name)
