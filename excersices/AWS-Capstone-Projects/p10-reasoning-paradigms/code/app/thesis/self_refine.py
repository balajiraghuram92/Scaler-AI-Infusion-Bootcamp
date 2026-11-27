"""AAPL thesis by self-refine (site 6.2). The model drafts a thesis and lists the figures it cites. Each round the code
checks those figures against the source, the model critiques, and a figure that is wrong forces a revise even if the
critic accepts. At most 2 rounds, so at most 5 calls: draft, then critique and refine per round."""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from langchain_core.language_models import BaseChatModel

from app.core.meter import Meter
from app.core.numbers_check import verify_numbers
from app.core.parsing import find_json_object
from app.thesis.facts import FACTS_TEXT, SOURCE

NAME = "thesis_self_refine"
MAX_ROUNDS = 2
THESIS_KEYS = ("thesis", "claims")
FIGURE_RULES = "Reply with one JSON object only: " + '{"thesis": "1-2 sentences per section: drivers, valuation, two risks", "claims": {' + ", ".join(f'"{k}": number' for k in SOURCE) + "}}."


@dataclass
class ThesisRun:
    thesis: str
    claims: dict[str, Decimal | None]
    issues: list[str]  # code's figure check on the final claims; [] means every figure matches the source
    llm_calls: int
    steps: list[str] = field(default_factory=list)


def run_thesis(model: BaseChatModel) -> ThesisRun:
    meter = Meter(model, NAME)
    steps: list[str] = []
    thesis, claims = _draft(meter, steps)
    for round_no in range(1, MAX_ROUNDS + 1):
        issues = verify_numbers(claims, SOURCE)  # code, no call
        verdict, problems = _critique(meter, thesis, claims)
        if issues:
            verdict, problems = "revise", f"{problems} Code check: {'; '.join(issues)}"
        steps.append(f"critique {round_no}: {verdict}")
        if verdict == "accept":
            break
        thesis, claims = _refine(meter, thesis, claims, problems)
        steps.append(f"refine {round_no}")
    issues = verify_numbers(claims, SOURCE)
    if issues:
        steps.append("error: figures still differ from the source")
    return ThesisRun(thesis=thesis, claims=claims, issues=issues, llm_calls=meter.llm_calls, steps=steps)


def _draft(meter: Meter, steps: list[str]) -> tuple[str, dict[str, Decimal | None]]:
    reply = meter.ask(f"Facts:\n{FACTS_TEXT}\n\nWrite a short investment thesis for AAPL. Cite only figures in the facts. {FIGURE_RULES}")
    obj = find_json_object(reply, THESIS_KEYS)
    if obj is None:
        steps.append("draft unreadable; no figures claimed")
        return reply.strip(), {key: None for key in SOURCE}
    return str(obj["thesis"]), _claims(obj)


def _critique(meter: Meter, thesis: str, claims: dict[str, Decimal | None]) -> tuple[str, str]:
    reply = meter.ask(
        f"Facts:\n{FACTS_TEXT}\n\nThesis:\n{thesis}\n\nFigures claimed: {_show(claims)}\n\n"
        "Review the thesis as an investment committee. Check that every figure is what the facts say. "
        'Reply with one JSON object only: {"verdict": "accept" or "revise", "problems": "short text"}.'
    )
    obj = find_json_object(reply, ("verdict",))
    if obj is None:
        return "revise", "critic reply was not valid JSON"
    verdict = "accept" if str(obj["verdict"]).strip().lower() == "accept" else "revise"
    return verdict, str(obj.get("problems", ""))


def _refine(
    meter: Meter, thesis: str, claims: dict[str, Decimal | None], problems: str
) -> tuple[str, dict[str, Decimal | None]]:
    reply = meter.ask(
        f"Facts:\n{FACTS_TEXT}\n\nPrevious thesis:\n{thesis}\n\nFigures claimed: {_show(claims)}\n"
        f"Problems found: {problems}\n\nRewrite the thesis so every figure matches the facts. {FIGURE_RULES}"
    )
    obj = find_json_object(reply, THESIS_KEYS)
    if obj is None:
        return thesis, claims  # an unreadable rewrite keeps the previous draft, and the code check still applies
    return str(obj["thesis"]), _claims(obj)


def _claims(obj: dict) -> dict[str, Decimal | None]:
    raw = obj.get("claims") if isinstance(obj.get("claims"), dict) else {}
    return {key: _decimal(raw.get(key)) for key in SOURCE}


def _decimal(value: object) -> Decimal | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return None


def _show(claims: dict[str, Decimal | None]) -> str:
    return ", ".join(f"{key}={value}" for key, value in claims.items())
