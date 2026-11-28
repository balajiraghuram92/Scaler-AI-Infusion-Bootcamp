"""Offline test helpers: a scripted chat model, a prompt recorder and canned replies. No network, no keys."""

import json
from pathlib import Path
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

FIXTURES = Path(__file__).parent / "fixtures"

LOOKUP_REPLY = json.dumps({"action": "get_ratio", "name": "current_ratio", "year": "FY2025"})
FINISH_REPLY = json.dumps({"action": "finish", "name": "", "year": ""})
SUMMARY_REPLY = json.dumps(
    {
        "key_points": [
            "Revenue rose 25 percent to 1,500 million dollars in fiscal 2025.",
            "Gross margin fell to 38 percent from 40 percent.",
            "Current ratio fell to 1.1 as receivables grew.",
        ],
        "guidance": "Fiscal 2026 revenue of 1,550 to 1,600 million dollars.",
        "risks": ["Port congestion on the Eastern route.", "A delayed fleet upgrade."],
        "quotes": [
            "Revenue for fiscal 2025 reached 1,500 million dollars, up 25 percent.",
            "We expect fiscal 2026 revenue of 1,550 to 1,600 million dollars.",
        ],
        "figures": {
            "revenue_usd_millions": 1500,
            "revenue_growth_yoy_pct": 25,
            "eps_usd": None,  # the call does not state EPS, so the model must write null
            "outlook": "positive",
        },
    }
)
DRAFT_REPLY = json.dumps(
    {
        "bullets": [
            "Blue Harbor Logistics signs a three-year lease for an Eastern hub [N1].",
            "Fuel costs squeeze freight margins [N2].",
        ]
    }
)
PASS_REPLY = json.dumps(
    {"accurate": True, "covers_guidance": True, "no_invented_numbers": True, "feedback": ""}
)
FAIL_REPLY = json.dumps(
    {"accurate": False, "covers_guidance": False, "no_invented_numbers": True, "feedback": "Mention the outlook."}
)
# The model names SELL on purpose. Python sets the stance from FY2025 ratios (HOLD), so the output must say HOLD.
PM_REPLY = json.dumps(
    {
        "stance": "SELL",
        "rationale": "Returns are solid, but liquidity is thin.",
        "key_risk": "A current ratio of 1.1 leaves little room for delay.",
    }
)
BULL_REPLY = "Revenue grew 25 percent to 1,500 million dollars in FY2025, and ROE was 0.1167."
BEAR_REPLY = "The current ratio fell to 1.1 in FY2025 and gross margin slipped to 38 percent."
JOURNAL_REPLY = json.dumps(
    {
        "conversation_summary": "Revenue rose 25 percent in FY2025 while the current ratio fell to 1.1.",
        "what_worked": "The stance followed the written thresholds.",
        "what_didnt_work": "The bear case leaned on one ratio.",
        "key_points": ["Watch the current ratio against the 1.2 buy line."],
    }
)


def happy_path_replies() -> list[str]:
    """Replies for one run with a passing news draft, in the order the graph calls the model."""
    return [
        LOOKUP_REPLY, FINISH_REPLY, SUMMARY_REPLY, DRAFT_REPLY, PASS_REPLY, BULL_REPLY, BEAR_REPLY, PM_REPLY,
        JOURNAL_REPLY,
    ]


class PromptRecorder(BaseCallbackHandler):
    """Records the text of every call made to the chat model it is attached to, so tests can count calls by role.

    raise_error is set, so a bug in this handler fails the test instead of being logged and skipped.
    """

    raise_error = True

    def __init__(self) -> None:
        super().__init__()
        self.prompts: list[str] = []

    def on_chat_model_start(self, serialized: Any, messages: Any, **kwargs: Any) -> None:
        self.prompts.append(str(messages[0][-1].content))

    def count_prefix(self, prefix: str) -> int:
        return sum(prompt.startswith(prefix) for prompt in self.prompts)


def scripted(*replies: str, recorder: PromptRecorder | None = None) -> GenericFakeChatModel:
    """A fake chat model that returns the replies in order. Running out of replies is a test failure.

    The recorder is attached to this model object, so it counts exactly the calls the graph makes to it.
    """
    callbacks = [recorder] if recorder is not None else None
    return GenericFakeChatModel(
        messages=iter([AIMessage(content=text) for text in replies]),
        callbacks=callbacks,
    )


def tool_call_model(name: str, args: dict[str, Any]) -> GenericFakeChatModel:
    """A fake chat model whose first reply is one scripted tool call."""
    call = {"name": name, "args": args, "id": "call-1"}
    return GenericFakeChatModel(messages=iter([AIMessage(content="", tool_calls=[call])]))
