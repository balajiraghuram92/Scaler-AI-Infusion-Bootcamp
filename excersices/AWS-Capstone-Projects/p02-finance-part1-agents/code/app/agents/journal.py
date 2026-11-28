"""Lab 2C journal: the model writes one journal page per run as EpisodicNote JSON. The graph files it under user_id."""

from langchain_core.runnables import Runnable

from app.core.llm_calls import InvalidReply, ask_json
from app.finance.prompts import journal_prompt
from app.finance.schemas import EpisodicNote
from app.state import CallState


def _run_facts(state: CallState) -> str:
    call = state.get("trade_call", {})
    return (
        f"Ticker {state['ticker']}, as of {state['as_of']}.\n"
        f"Stance (set by Python): {call.get('stance', 'n/a')}. Key risk: {call.get('key_risk', 'n/a')}.\n"
        f"Bull case: {state.get('bull_case', '')}\n"
        f"Bear case: {state.get('bear_case', '')}\n"
        f"Warnings so far: {state.get('warnings', [])}"
    )


def write_journal(state: CallState, *, llm: Runnable) -> dict:
    """Return the journal as a dict, or {} with a warning when the reply is not valid JSON."""
    try:
        note = ask_json(llm, journal_prompt(_run_facts(state)), EpisodicNote)
    except InvalidReply as exc:
        return {"journal": {}, "warnings": [f"journal skipped: {exc}"]}
    return {"journal": note.model_dump()}
