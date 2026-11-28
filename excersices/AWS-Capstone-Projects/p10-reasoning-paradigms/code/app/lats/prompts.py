"""Prompts for the three LATS calls: propose K trims, score one trajectory, reflect on a failure. Rubrics from site 6.8 as text."""

import json

from app.lats.trim_env import TrimState

PROPOSE_SYSTEM = (
    "You are a trade-construction agent reducing tech exposure. Propose K distinct trims. "
    "The K candidates must differ in names, slice size or concentration. "
    "Reply with one fenced JSON array of K objects, each with positions (list of tickers), "
    "percent_each (number) and rationale (short text). No other text."
)
EVAL_SYSTEM = (
    "You score one tech-trim trajectory from 1 to 10. Use these criteria: "
    "6-10 progress on target exposure keeps pace with elapsed time, slippage below 8 bps per child order; "
    "3-5 on pace but slippage between 8 and 15 bps, or concentrated residual; "
    "1-2 behind schedule, or slippage above 15 bps on any child order. "
    "End your reply with one line: SCORE: <integer 1-10>."
)
REFLECT_SYSTEM = (
    "You reflect on a failed tech-trim trajectory. Name the single decision that caused the shortfall "
    "and phrase it as a rule. End your reply with exactly one line: LESSON: When <situation>, do <action>."
)


def propose_prompt(state: TrimState, k: int, lessons: list[str]) -> str:
    notes = "\n".join(f"- {lesson}" for lesson in lessons) or "- none yet"
    return (
        f"Current tech exposure: {state.tech_exposure_pct}%. Target: {state.target_pct}%. K = {k}.\n"
        f"Lessons from earlier attempts:\n{notes}"
    )


def trajectory(parent: TrimState, proposal: dict, child: TrimState, observation: str) -> str:
    return (
        f"Starting tech exposure: {parent.tech_exposure_pct}%\n"
        f"Action: trim {json.dumps(proposal['positions'])} by {proposal['percent_each']}% each\n"
        f"Rationale: {proposal.get('rationale', '')}\n"
        f"Observation: {observation}\n"
        f"Resulting tech exposure: {child.tech_exposure_pct}%\n"
        f"Target: {child.target_pct}%"
    )
