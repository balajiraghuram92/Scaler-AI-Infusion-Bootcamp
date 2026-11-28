"""The agentic router and the graders.

Router (plain Python, no model): decides whether vendor research runs, from the vendor's domain and the requirement list.
Graders (one model call each): check a 'met' policy answer, or a 'verified' vendor check, against its own quotes.
A grader reads JSON parsed into GradeReply. A bad reply means not supported, so the answer drops to unknown (fail closed).
"""

import re
import time
from collections.abc import Callable
from typing import Literal, NamedTuple

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field, ValidationError

from app.core.llminfo import LLM_TRANSIENT
from app.core.retry import RetryExhausted, call_with_retry
from app.graph.state import ReviewState
from app.schemas import Finding, Requirement, Vendor, VendorCheck

POLICY_GRADER_MARK = "[GRADER: policy claim]"
CHECK_GRADER_MARK = "[GRADER: vendor check]"
RESEARCH_CATEGORIES = frozenset({"licence", "incident", "certification", "ownership", "financial", "security"})
DOMAIN_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)
GRADER_FORMAT = (
    'Reply with JSON only, no other text: {"supported": true or false, "reason": "one short sentence"}. '
    "Say supported only when the quoted text itself supports the statement."
)


class RouteDecision(NamedTuple):
    run: bool
    reason: str


class GradeReply(BaseModel):
    supported: bool
    reason: str = Field(default="", max_length=300)


def route_research(vendor: Vendor, requirements: list[Requirement]) -> RouteDecision:
    """Research runs only for a plain hostname and at least one must-have control the open web can check."""
    domain = vendor.domain.strip().lower()
    if not DOMAIN_RE.match(domain):
        return RouteDecision(False, "vendor domain is not a plain hostname; no open-web checks")
    if not any(r.must_have and r.category in RESEARCH_CATEGORIES for r in requirements):
        return RouteDecision(False, "no must-have requirement in a category the open web can check")
    return RouteDecision(True, f"open-web checks on {domain}")


def route_after_rules(state: ReviewState) -> Literal["vendor_checks", "risk_level"]:
    return "vendor_checks" if state.get("route_research") else "risk_level"


def parse_grade(text: str) -> GradeReply:
    """JSON text into GradeReply. Anything else is 'not supported' (fail closed)."""
    cleaned = FENCE_RE.sub("", text or "").strip()
    try:
        return GradeReply.model_validate_json(cleaned)
    except ValidationError:
        return GradeReply(supported=False, reason="grader reply was not valid JSON")


def _ask(model: BaseChatModel, prompt: str, *, sleep: Callable[[float], None] = time.sleep) -> GradeReply:
    """One grader call. Transient provider errors are retried a bounded number of times (S15). After that, or on any
    other error, the grader fails closed and the reason keeps the error type name and the attempt count."""
    try:
        reply = call_with_retry(lambda: model.invoke(prompt), transient=LLM_TRANSIENT, sleep=sleep)
    except RetryExhausted as exc:
        return GradeReply(supported=False, reason=f"grader call failed ({exc})")
    except Exception as exc:  # provider error: keep the type name only, and fail closed
        return GradeReply(supported=False, reason=f"grader call failed ({type(exc).__name__})")
    return parse_grade(str(reply.content))


def grade_policy_finding(model: BaseChatModel, requirement: Requirement, finding: Finding) -> Finding:
    """A 'met' policy answer stands only if its quotes support the requirement. Other verdicts pass through."""
    if finding.verdict != "met":
        return finding
    if not finding.citations:
        grade = GradeReply(supported=False, reason="met without a citation")
    else:
        quotes = "\n".join(f'- "{c.quote}"' for c in finding.citations)
        prompt = (
            f"{POLICY_GRADER_MARK}\nRequirement: {requirement.text}\nVerdict given: met\n"
            f"Quoted evidence:\n{quotes}\n{GRADER_FORMAT}"
        )
        grade = _ask(model, prompt)
    if grade.supported:
        return finding
    return finding.model_copy(update={"verdict": "unknown", "rationale": f"grader: {grade.reason}"})


def grade_check(model: BaseChatModel, check: VendorCheck) -> VendorCheck:
    """A 'verified' vendor check stands only if its quotes support the question. Other verdicts pass through."""
    if check.verdict != "verified":
        return check
    if not check.citations:
        grade = GradeReply(supported=False, reason="verified without a citation")
    else:
        quotes = "\n".join(f'- "{c.quote}"' for c in check.citations)
        prompt = (
            f"{CHECK_GRADER_MARK}\nQuestion: {check.question}\nVerdict given: verified\n"
            f"Quoted evidence:\n{quotes}\n{GRADER_FORMAT}"
        )
        grade = _ask(model, prompt)
    return check if grade.supported else check.model_copy(update={"verdict": "unknown"})
