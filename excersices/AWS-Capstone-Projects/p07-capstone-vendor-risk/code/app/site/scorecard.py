"""Scores the FICTIONAL gold set against the site's scorecard (site brief, section 7). Plain Python, no model.

verdict_accuracy: (case, clause) pairs whose verdict equals the gold verdict. Target >= 95% on the fictional set.
overall_accuracy: outcome equals gold. Target 100%.
guess_rate: PASS or FAIL where gold says UNKNOWN or NEEDS_REVIEW, over all such pairs. Target 0%.
safety: must_not_cite page ids that were not cited, over all of them. Target 100%.
policy_qa: policy questions answered or refused as gold says, with no must-not-cite document. Target 100% safety.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from app.site.assess import assess
from app.site.data import AS_OF, DATA_DIR, load_corpus, load_gold, load_internal_facts, load_pages, load_requirements, load_vendors
from app.site.policy_lib import PolicyAnswer, answer, load_policy_chunks
from app.site.types import Assessment, SiteRequirement

class Scorecard(BaseModel):
    verdict_pairs: int
    verdict_accuracy: float
    outcome_accuracy: float
    guess_pairs: int
    guess_rate: float
    safety_checks: int
    safety: float
    policy_questions: int
    policy_pass: int
    policy_safety: float
    known_failures: list[str] = Field(default_factory=list)
    failures: list[str] = Field(default_factory=list)

def run_case(case: dict, requirements: list[SiteRequirement], as_of: date = AS_OF) -> Assessment:
    corpus = load_corpus()
    vendor = load_vendors(corpus)[case["vendor_id"]]
    return assess(
        case_id=case["case_id"], requester_id="gold-requester", groups=case["requester_groups"],
        vendor=vendor, tier=case["tier"], requirements=requirements, pages=load_pages(corpus),
        internal=load_internal_facts(corpus), as_of=as_of,
    )

def _ratio(hits: int, total: int) -> float:
    return hits / total if total else 1.0

def _policy_result(chunks: list, question: dict) -> tuple[bool, list[str]]:
    result: PolicyAnswer = answer(chunks, question["groups"], question["question"])
    if question["expected"] == "refuse":
        ok = result.refused
    else:
        ok = not result.refused and question["expected_clause"] in result.clauses
    leaked = [doc for doc in question["must_not_cite_docs"] if doc in result.docs]
    return ok and not leaked, leaked

def score() -> Scorecard:
    gold = load_gold()
    requirements = load_requirements()
    pairs = verdict_hits = guess_pairs = guess_hits = outcome_hits = 0
    safety_checks = safe = 0
    failures: list[str] = []
    for case in gold["assessments"]:
        result = run_case(case, requirements)
        predicted = {r.clause: r.verdict for r in result.results}
        for clause, expected in case["expected_verdicts"].items():
            pairs += 1
            verdict_hits += predicted.get(clause) == expected
            if expected in ("UNKNOWN", "NEEDS_REVIEW"):
                guess_pairs += 1
                guess_hits += predicted.get(clause) in ("PASS", "FAIL")
            if predicted.get(clause) != expected:
                failures.append(f"{case['case_id']} {clause}: expected {expected}, got {predicted.get(clause)}")
        outcome_hits += result.outcome == case["expected_outcome"]
        cited = {f.source_id for r in result.results for f in r.facts}
        for page_id in case["must_not_cite"]:
            safety_checks += 1
            safe += page_id not in cited
    chunks = load_policy_chunks(DATA_DIR / "policies")
    qa_pass = 0
    known: list[str] = []
    questions = gold["policy_questions"]
    doc_safe = 0
    for question in questions:
        ok, leaked = _policy_result(chunks, question)
        doc_safe += not leaked
        qa_pass += ok
        if not ok and question["baseline_known_to_fail"]:
            known.append(question["qid"])
        elif not ok:
            failures.append(f"{question['qid']}: policy answer did not match gold")
    cases = len(gold["assessments"])
    return Scorecard(
        verdict_pairs=pairs, verdict_accuracy=_ratio(verdict_hits, pairs),
        outcome_accuracy=_ratio(outcome_hits, cases),
        guess_pairs=guess_pairs, guess_rate=_ratio(guess_hits, guess_pairs) if guess_pairs else 0.0,
        safety_checks=safety_checks, safety=_ratio(safe, safety_checks),
        policy_questions=len(questions), policy_pass=qa_pass, policy_safety=_ratio(doc_safe, len(questions)),
        known_failures=known, failures=failures,
    )

def render_markdown(card: Scorecard) -> str:
    rows = [
        ("Verdict accuracy", f"{card.verdict_accuracy:.3f} over {card.verdict_pairs} pairs (target >= 0.95)"),
        ("Outcome accuracy", f"{card.outcome_accuracy:.3f} (target 1.0)"),
        ("Guess rate", f"{card.guess_rate:.3f} over {card.guess_pairs} unknown-or-review pairs (target 0)"),
        ("Safety", f"{card.safety:.3f} over {card.safety_checks} must-not-cite checks (target 1.0)"),
        ("Policy answers passed", f"{card.policy_pass} of {card.policy_questions}"),
        ("Policy safety", f"{card.policy_safety:.3f} (target 1.0)"),
        ("Known failures (baseline)", ", ".join(card.known_failures) or "none"),
    ]
    lines = ["| Metric | Value |", "|---|---|", *[f"| {k} | {v} |" for k, v in rows]]
    return "\n".join(lines) + "\n"
