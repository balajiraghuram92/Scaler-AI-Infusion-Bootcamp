"""Three-agent trade call: bull analyst, bear analyst, portfolio manager. The stance and watchlist are set in Python.

The model writes words. An output guardrail reports any number in the PM's words that no fact supports.
"""

from langchain_core.runnables import Runnable

from app.core.llm_calls import InvalidReply, ask_json, ask_text
from app.finance.decision import stance_from_ratios, watchlist
from app.finance.guards import unsupported_numbers
from app.finance.prompts import analyst_prompt, format_ratios, pm_prompt
from app.finance.retriever import latest_year, ratios_for_year
from app.finance.schemas import PMNotes, TradeCall
from app.state import CallState


def _facts(state: CallState) -> str:
    return (
        f"Ratios:\n{format_ratios(state['ratios'])}\n"
        f"Ratio lookups: {state.get('lookups', [])}\n"
        f"Call summary: {state.get('summary', {})}\n"
        f"News digest: {state.get('news_draft', {}).get('bullets', [])}"
    )


def bull_analyst(state: CallState, *, llm: Runnable) -> dict:
    return {"bull_case": ask_text(llm, analyst_prompt("bull", _facts(state)))}


def bear_analyst(state: CallState, *, llm: Runnable) -> dict:
    return {"bear_case": ask_text(llm, analyst_prompt("bear", _facts(state)))}


def portfolio_manager(state: CallState, *, llm: Runnable) -> dict:
    latest = ratios_for_year(state["ratios"], latest_year(state["ratios"]))
    stance = stance_from_ratios(latest)  # Python decides
    watch = watchlist(latest)  # Python decides
    prompt = pm_prompt(
        stance,
        format_ratios(state["ratios"]),
        state.get("bull_case", ""),
        state.get("bear_case", ""),
        state.get("recalled_notes", []),
    )
    try:
        notes = ask_json(llm, prompt, PMNotes)
    except InvalidReply as exc:
        call = TradeCall(
            stance=stance,
            rationale="No rationale: the model reply was invalid.",
            key_risk="Unknown",
            watchlist=watch,
        )
        return {"trade_call": call.model_dump(), "warnings": [f"PM rationale skipped: {exc}"]}
    facts = format_ratios(state["ratios"]) + state.get("bull_case", "") + state.get("bear_case", "")
    unsupported = unsupported_numbers(f"{notes.rationale} {notes.key_risk}", facts)
    call = TradeCall(stance=stance, rationale=notes.rationale, key_risk=notes.key_risk, watchlist=watch)
    update: dict = {"trade_call": call.model_dump()}
    if unsupported:
        update["warnings"] = [f"PM text has numbers not found in the facts: {', '.join(unsupported)}"]
    return update
