"""Earnings-call summariser. The LLM writes CallSummary JSON; code keeps only quotes found in the transcript."""

from langchain_core.runnables import Runnable

from app.core.llm_calls import InvalidReply, ask_json
from app.finance.prompts import summary_prompt
from app.finance.quotes import split_quotes
from app.finance.schemas import CallSummary
from app.state import CallState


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
