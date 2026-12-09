"""Earnings-call summariser. The LLM writes CallSummary JSON; code keeps only quotes found in the transcript."""

from langchain_core.runnables import Runnable

from bots.finance_agent.core.llm_calls import InvalidReply, ask_json
from bots.finance_agent.finance.prompts import summary_prompt
from bots.finance_agent.finance.quotes import split_quotes
from bots.finance_agent.finance.schemas import CallSummary
from bots.finance_agent.state import CallState


def summarise_call(state: CallState, *, llm: Runnable) -> dict:
    transcript = state["transcript"]
    try:
        summary = ask_json(llm, summary_prompt(transcript, state["as_of"]), CallSummary)
    except InvalidReply as exc:
        return {"summary": {}, "warnings": [f"summary skipped: {exc}"]}
    kept, rejected = split_quotes(summary.quotes, transcript)
    warnings = [f"dropped quote not found in transcript: {quote[:60]}" for quote in rejected]
    grounded = summary.model_copy(update={"quotes": kept})
    return {"summary": grounded.model_dump(), "warnings": warnings}
