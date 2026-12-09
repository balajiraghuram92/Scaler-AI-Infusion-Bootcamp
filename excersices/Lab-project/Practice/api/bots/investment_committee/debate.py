"""Bull and bear debate nodes with bounded rounds and mandatory fact_id citations."""

import json
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig

from bots.investment_committee.schemas import Argument, Company, Point, ask_json, check_cited, CitationError

MAX_DEBATE_ROUNDS = 2


def validate_points(points: list[Point], fact_ids: set[str]) -> None:
    for point in points:
        label = f"point {point.text[:40]!r}"
        if not point.fact_ids:
            raise CitationError(f"{label}: no fact id")
        for fact_id in point.fact_ids:
            check_cited(label, fact_id, fact_ids)


def debate_prompt(stance: str, company: Company, transcript: list[dict[str, Any]]) -> str:
    side = "FOR buying" if stance == "bull" else "AGAINST buying"
    facts = "\n".join(f"{f.fact_id}: {f.text}" for f in company.facts)
    so_far = json.dumps(transcript, ensure_ascii=False) if transcript else "(none yet)"
    return (
        f"ROLE:{stance}_analyst\n"
        f"You are the {stance} analyst on an investment committee. Argue {side} {company.name}.\n"
        'Reply with JSON only: {"points": [{"text": "...", "fact_ids": ["F-01"]}]}\n'
        "Every point must cite at least one fact_id from the list.\n"
        f"Facts:\n{facts}\nTranscript so far: {so_far}"
    )


def make_debater(llm: BaseChatModel, stance: str):
    def speak(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        transcript = state.get("transcript", [])
        round_no = state.get("rounds", 0) + 1
        argument = ask_json(llm, debate_prompt(stance, company, transcript), Argument)
        validate_points(argument.points, {f.fact_id for f in company.facts})
        update: dict[str, Any] = {
            "transcript": [
                {"round": round_no, "stance": stance, "points": [p.model_dump() for p in argument.points]}
            ],
            "audit": [{"node": stance, "round": round_no, "status": "done"}],
        }
        if stance == "bear":
            update["rounds"] = round_no
        return update

    return speak


def route_after_bear(state: dict[str, Any]) -> str:
    return "bull" if state.get("rounds", 0) < MAX_DEBATE_ROUNDS else "risk_officer"
