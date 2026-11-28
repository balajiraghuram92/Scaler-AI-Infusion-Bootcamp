"""Graph nodes for drafting with citations, the two LLM graders, and the two exits."""

from app.graph.citations import find_citation_problems
from app.graph.deps import Deps
from app.graph.parsing import parse_grade, parse_model
from app.graph.prompts import (
    ANSWER_RULES,
    GENERATOR_RULES,
    GROUNDING_RULES,
    ROLE_ANSWER_GRADER,
    ROLE_GENERATOR,
    ROLE_GROUNDING,
    answer_payload,
    ask,
    generator_payload,
    grounding_payload,
)
from app.graph.schemas import DraftAnswer
from app.graph.state import REFUSAL_TEXT, AgentState


def cited_ids(draft: DraftAnswer) -> list[str]:
    """Every passage id the draft cites, once each, in first-cited order."""
    ids: list[str] = []
    for claim in draft.claims:
        for cid in claim.cites:
            if cid not in ids:
                ids.append(cid)
    return ids


def answer_text(draft: DraftAnswer) -> str:
    return " ".join(claim.text for claim in draft.claims)


def generate(state: AgentState, deps: Deps) -> dict:
    raw = ask(
        deps.llm,
        ROLE_GENERATOR,
        GENERATOR_RULES,
        generator_payload(state["question"], state.get("evidence", []), state.get("feedback", "")),
        deps.gate, deadline=state.get("deadline"),
    )
    try:
        draft: DraftAnswer | None = parse_model(raw, DraftAnswer)
    except ValueError:
        draft = None  # the citation check reports it, so the loop retries instead of crashing
    return {
        "draft": draft,
        "rounds": state.get("rounds", 0) + 1,
        "feedback": "",
        "trace": ["generate"],
    }


def verify_citations(state: AgentState, deps: Deps) -> dict:
    problems = find_citation_problems(
        state.get("draft"), state.get("evidence", []), deps.settings.min_coverage
    )
    return {"problems": problems, "feedback": "; ".join(problems), "trace": ["verify_citations"]}


def grade_grounding(state: AgentState, deps: Deps) -> dict:
    draft = state["draft"]
    ids = set(cited_ids(draft))
    cited = [p for p in state.get("evidence", []) if p.passage_id in ids]
    payload = grounding_payload(draft, cited)
    raw = ask(deps.llm, ROLE_GROUNDING, GROUNDING_RULES, payload, deps.gate, deadline=state.get("deadline"))
    grounded = parse_grade(raw).verdict == "yes"
    return {
        "grounded": grounded,
        "feedback": "" if grounded else "a claim goes beyond its cited passages",
        "trace": ["grade_grounding"],
    }


def grade_answer(state: AgentState, deps: Deps) -> dict:
    raw = ask(
        deps.llm,
        ROLE_ANSWER_GRADER,
        ANSWER_RULES,
        answer_payload(state["question"], answer_text(state["draft"])),
        deps.gate, deadline=state.get("deadline"),
    )
    answers = parse_grade(raw).verdict == "yes"
    return {
        "answers_question": answers,
        "feedback": "" if answers else "the answer does not address the question",
        "trace": ["grade_answer"],
    }


def finalize(state: AgentState, deps: Deps) -> dict:
    draft = state["draft"]
    sources = {p.passage_id: p.source for p in state.get("evidence", [])}
    ids = cited_ids(draft)
    lines = [f"- {claim.text} [{', '.join(claim.cites)}]" for claim in draft.claims]
    footer = [f"[{cid}] {sources[cid]}" for cid in ids]
    reply = "\n".join(lines) + "\n\nSources:\n" + "\n".join(footer)
    return {"reply": reply, "citations": ids, "trace": ["finalize"]}


def refuse(state: AgentState, deps: Deps) -> dict:
    return {"reply": REFUSAL_TEXT, "citations": [], "trace": ["refuse"]}
