"""Prompt builders. Each prompt names its role on the first line and ends with the JSON shape it wants."""

from decimal import Decimal
from typing import Any

HOUSE_STYLE = (
    "Plain English for a fund team. Name each number with its unit and fiscal year. "
    "Use only the facts in this prompt. Do not give personal investment advice."
)


def format_ratios(ratios: dict[str, dict[str, str]]) -> str:
    return "\n".join(
        f"{year}: " + ", ".join(f"{name} {value}" for name, value in values.items())
        for year, values in sorted(ratios.items())
    )


def news_block(news: list[dict[str, Any]]) -> str:
    return "\n".join(f"[{item['id']}] {item['date']} {item['headline']}: {item['text']}" for item in news)


def summary_prompt(transcript: str, as_of: str) -> str:
    """Lab 1B: the prompt states today's date, because the model cannot know it from training."""
    return (
        "ROLE: summariser. Summarise this earnings call for the fund team.\n"
        f"AS OF: {as_of}. The transcript is the only source; the model has no live data.\n"
        f"STYLE: {HOUSE_STYLE}\n"
        "Quotes must be copied word for word from the transcript.\n"
        'Reply with JSON only: {"key_points": [3 to 5 strings], "guidance": "string", '
        '"risks": ["string"], "quotes": ["sentence copied from the transcript"], '
        '"figures": {"revenue_usd_millions": number, "revenue_growth_yoy_pct": number (25 means +25%), '
        '"eps_usd": number or null if not stated, "outlook": "positive" or "neutral" or "negative"}}\n\n'
        f"TRANSCRIPT:\n{transcript}"
    )


def writer_prompt(news: list[dict[str, Any]], ratios_text: str, previous: list[str], feedback: str) -> str:
    previous_text = "\n".join(previous) if previous else "none (first draft)"
    return (
        "ROLE: news writer. Write a news digest of 1 to 5 bullets about the company.\n"
        f"STYLE: {HOUSE_STYLE}\n"
        "Each bullet cites its source id in square brackets, for example [N1]. Use only the news below.\n"
        f"RATIOS:\n{ratios_text}\n"
        f"NEWS:\n{news_block(news)}\n"
        f"Your previous bullets: {previous_text}\n"
        f"Review feedback to fix: {feedback or 'none'}\n"
        'Reply with JSON only: {"bullets": ["string"]}'
    )


def evaluator_prompt(draft: str, news_text: str, transcript: str, ratios_text: str) -> str:
    return (
        "ROLE: evaluator. Score the draft against this rubric. Each check is true or false.\n"
        "RUBRIC: accurate = every claim matches the news items or the transcript. "
        "covers_guidance = the digest mentions the company's outlook when the transcript gives one. "
        "no_invented_numbers = every number appears in the ratios, news or transcript.\n"
        f"DRAFT:\n{draft}\n\nNEWS:\n{news_text}\n\nRATIOS:\n{ratios_text}\n\nTRANSCRIPT:\n{transcript}\n\n"
        'Reply with JSON only: {"accurate": true or false, "covers_guidance": true or false, '
        '"no_invented_numbers": true or false, "feedback": "one sentence on what to fix"}'
    )


def ratio_step_prompt(ratios: dict[str, dict[str, str]], observations: list[str]) -> str:
    """Names and years only, never values: the model must fetch each number through the tool."""
    names = sorted({name for values in ratios.values() for name in values})
    seen = "\n".join(observations) if observations else "none yet"
    return (
        "ROLE: ratio lookup. Choose the next ratio and year to fetch with get_ratio, "
        "or finish when you have what the analysts need. Do not guess any value.\n"
        f"RATIO NAMES: {', '.join(names)}\nYEARS: {', '.join(sorted(ratios))}\n"
        f"LOOKUPS SO FAR:\n{seen}\n"
        'Reply with JSON only: {"action": "get_ratio" or "finish", "name": "ratio name, or empty", '
        '"year": "year label, or empty"}'
    )


def analyst_prompt(side: str, facts: str) -> str:
    return (
        f"ROLE: {side} analyst. Argue the {side} case for the stock using only the facts below. "
        "Write 3 to 5 sentences of plain text, no JSON. Quote numbers exactly as given, with their fiscal year.\n"
        f"FACTS:\n{facts}"
    )


def pm_prompt(stance: str, ratios_text: str, bull: str, bear: str, notes: list[str]) -> str:
    notes_text = "\n".join(notes) if notes else "none"
    return (
        "ROLE: portfolio manager. "
        f"The house rules have already set the stance to {stance}. Do not change it. "
        "Write the rationale for that stance and the single key risk. Use only numbers from the facts.\n"
        f"STYLE: {HOUSE_STYLE}\n"
        f"RATIOS:\n{ratios_text}\nBULL CASE: {bull}\nBEAR CASE: {bear}\n"
        f"EARLIER NOTES FOR THIS CLIENT (context only, not facts): {notes_text}\n"
        'Reply with JSON only: {"rationale": "string", "key_risk": "string"}'
    )


def journal_prompt(run_facts: str) -> str:
    """Lab 2C: the model writes one journal page about the run. Code files it; the model does not choose the key."""
    return (
        "ROLE: journal writer. Write one journal page about this run for the analyst's future self. "
        "Keep only what the run shows; do not add market news.\n"
        f"STYLE: {HOUSE_STYLE}\n"
        f"RUN:\n{run_facts}\n"
        'Reply with JSON only: {"conversation_summary": "3 to 5 sentences", "what_worked": "string", '
        '"what_didnt_work": "string", "key_points": ["1 to 3 lessons"]}'
    )


def rebalance_prompt(
    history: list[dict[str, str]],
    user_text: str,
    weights: dict[str, Decimal],
    violations: list[str],
) -> str:
    """Lab 2B: every earlier turn is pasted in, because each call starts with an empty model memory."""
    transcript = "\n".join(f'{m["role"]}: """{m["content"]}"""' for m in history) or "none yet"
    weights_text = ", ".join(f"{name} {pct}%" for name, pct in weights.items())
    return (
        "ROLE: rebalancing assistant. Propose trades that fix the rule violations, explain each trade, "
        "and state any assumption you had to make.\n"
        f"STYLE: {HOUSE_STYLE}\n"
        f"CURRENT WEIGHTS: {weights_text}\n"
        f"RULE VIOLATIONS: {'; '.join(violations) or 'none'}\n"
        f"EARLIER CHAT:\n{transcript}\n"
        f"CLIENT SAYS: {user_text}\n"
        "Reply in plain text, no JSON."
    )
