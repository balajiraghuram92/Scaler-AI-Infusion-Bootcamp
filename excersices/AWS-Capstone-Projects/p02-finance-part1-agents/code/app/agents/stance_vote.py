"""Optional self-consistency check on the PM's stance (site 2.5, DESIGN open question 8, decided 28 Nov).

Off by default (`pm_vote_paths=0` in build_graph). When on, the model answers AGREE or DISAGREE several times
and Python counts the answers. The stance itself never changes: Python sets it. A split or a DISAGREE majority
only adds a warning to the memo.
"""

from langchain_core.runnables import Runnable

from app.finance.consistency import self_consistency

AGREE = "AGREE"
DISAGREE = "DISAGREE"


def stance_prompt(stance: str, facts: str) -> str:
    return (
        f"A rule in Python set the stance to {stance} from the ratios below. Think briefly, step by step, about "
        "whether the facts support that stance. Do not use any number that is not in the facts.\n"
        f"Facts:\n{facts}\n"
        f"End with one line: FINAL: {AGREE} or FINAL: {DISAGREE}."
    )


def stance_vote_warnings(llm: Runnable, stance: str, facts: str, paths: int) -> list[str]:
    """Return an empty list when the majority agrees, otherwise one warning that shows the vote."""
    winner, labels = self_consistency(llm, stance_prompt(stance, facts), paths=paths)
    if winner == AGREE:
        return []
    shown = ", ".join(labels)
    if winner is None:
        return [f"stance vote split with no majority ({shown}); the stance {stance} stands, check it by hand"]
    return [f"stance vote disagrees with {stance} ({shown})"]
