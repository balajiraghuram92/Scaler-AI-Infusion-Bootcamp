"""Evaluator-optimizer news loop: writer drafts, code checks the sources, evaluator scores a rubric, writer revises.

At most 3 writer rounds. The code check (window, allowed source, cited id) runs first and never calls the model.
"""

import datetime
from typing import Literal

from langchain_core.runnables import Runnable

from bots.finance_agent.core.llm_calls import InvalidReply, ask_json
from bots.finance_agent.finance.news_rules import check_news_draft
from bots.finance_agent.finance.prompts import evaluator_prompt, format_ratios, news_block, writer_prompt
from bots.finance_agent.finance.schemas import NewsDraft, NewsItem, RubricVerdict
from bots.finance_agent.state import CallState

MAX_NEWS_ROUNDS = 3
NO_DRAFT = "No valid draft this round."  # placeholder for an unparsed writer reply; evaluate_news never passes it


def write_news(state: CallState, *, llm: Runnable) -> dict:
    round_no = state.get("news_round", 0) + 1
    previous = state.get("news_draft", {}).get("bullets", [])
    prompt = writer_prompt(
        state["news"],
        format_ratios(state["ratios"]),
        previous,
        state.get("news_feedback", ""),
    )
    try:
        bullets = ask_json(llm, prompt, NewsDraft).bullets
    except InvalidReply:
        bullets = [NO_DRAFT]
    return {"news_draft": {"bullets": bullets}, "news_round": round_no}


def _failed(feedback: str) -> RubricVerdict:
    return RubricVerdict(accurate=False, covers_guidance=False, no_invented_numbers=False, feedback=feedback)


def evaluate_news(state: CallState, *, llm: Runnable) -> dict:
    bullets = state["news_draft"]["bullets"]
    as_of = datetime.date.fromisoformat(state["as_of"])  # required: the window depends on it
    items = [NewsItem.model_validate(item) for item in state["news"]]
    if bullets == [NO_DRAFT]:  # writer reply did not parse: fail it without a model call
        verdict = _failed("The writer reply was invalid; redraft the bullets.")
    elif problems := check_news_draft(bullets, items, as_of):  # code check first: no model call
        verdict = _failed("Source check failed: " + "; ".join(problems[:3]))
    else:
        prompt = evaluator_prompt(
            "\n".join(bullets),
            news_block(state["news"]),
            state["transcript"],
            format_ratios(state["ratios"]),
        )
        try:
            verdict = ask_json(llm, prompt, RubricVerdict)
        except InvalidReply:
            verdict = _failed("The evaluator reply was invalid; redraft the bullets.")
    update: dict = {"news_passed": verdict.passed, "news_feedback": verdict.feedback}
    if not verdict.passed and state.get("news_round", 0) >= MAX_NEWS_ROUNDS:
        update["warnings"] = ["news digest not verified after 3 rounds; last draft kept"]
    return update


def route_after_eval(state: CallState) -> Literal["write_news", "bull_analyst"]:
    """Loop back to the writer only while the draft fails and rounds remain."""
    if state.get("news_passed") or state.get("news_round", 0) >= MAX_NEWS_ROUNDS:
        return "bull_analyst"
    return "write_news"
