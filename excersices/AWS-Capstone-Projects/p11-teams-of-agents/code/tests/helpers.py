"""Test doubles and scripted replies. Everything here runs offline: no network, no keys."""

import json
from pathlib import Path
from typing import Any

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from pydantic import Field

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class ScriptOverrun(BaseException):
    """More model calls than scripted. A BaseException, so the node guard (which catches Exception) cannot retry it."""


class RecordingFakeChat(FakeListChatModel):
    """Replies come from `responses`, in order. Asking for more replies than were scripted fails the test."""

    seen: list[str] = Field(default_factory=list)

    def _call(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any) -> str:
        if len(self.seen) >= len(self.responses):
            raise ScriptOverrun(f"LLM asked {len(self.seen) + 1} times; {len(self.responses)} replies scripted")
        self.seen.append(str(messages[-1].content))
        return super()._call(messages, stop=stop, run_manager=run_manager, **kwargs)


def reply(obj: dict[str, Any]) -> str:
    return json.dumps(obj)


def intake(category: str) -> str:
    return reply({"category": category})


def extraction(items: list[tuple[str, str, str]], total: str) -> str:
    rows = [{"item_id": i, "description": d, "amount": a} for i, d, a in items]
    return reply({"items": rows, "printed_total": total})


def findings(*rows: tuple[str, str | None, str]) -> str:
    return reply({"findings": [{"item_id": i, "clause_id": c, "finding": f} for i, c, f in rows]})


def fraud_clear() -> str:
    return reply({"verdict": "clear", "reason": "consistent with the invoice"})


def argument(*points: tuple[str, list[str]]) -> str:
    return reply({"points": [{"text": text, "fact_ids": ids} for text, ids in points]})


def chair(decision: str, *fact_ids: str, confidence: int = 80) -> str:
    return reply({"decision": decision, "confidence": confidence, "rationale": "scripted rationale",
                  "cited_fact_ids": list(fact_ids)})


# Scripted LLM replies for the fixture claims, in the order the graph asks for them.
def script_c1001() -> list[str]:
    return [
        intake("dental"),
        extraction([("L1", "Root canal treatment", "9000.00"),
                    ("L2", "Teeth whitening (cosmetic)", "3000.00")], "12000.00"),
        findings(("L2", "CL-7.2", "Whitening is cosmetic and excluded.")),
        fraud_clear(),
    ]


def script_c1002() -> list[str]:  # rejected by coverage (CL-7.2); no fraud LLM call
    return [
        intake("hospitalisation"),
        extraction([("L1", "Cosmetic rhinoplasty surgery", "85000.00")], "85000.00"),
        findings(("L1", "CL-7.2", "Rhinoplasty is cosmetic.")),
    ]


def script_c1003() -> list[str]:  # rejected by the EARLY_CLAIM rule; no fraud LLM call
    return [
        intake("day_care"),
        extraction([("L1", "Day-care chemotherapy session", "25000.00")], "25000.00"),
        findings(),
    ]


def script_c1004() -> list[str]:  # approved and capped at 150000.00
    return [
        intake("hospitalisation"),
        extraction([("L1", "Room and nursing charges", "120000.00"),
                    ("L2", "Surgeon fees", "200000.00")], "320000.00"),
        findings(),
        fraud_clear(),
    ]
