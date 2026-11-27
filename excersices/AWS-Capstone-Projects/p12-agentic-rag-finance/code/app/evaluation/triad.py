"""RAG triad: three LLM judges score context relevance, groundedness and answer relevance (JSON out).
Plain Python decides pass or fail. A judge whose output cannot be read scores 0.0, so it fails closed."""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel

from app.llm.json_io import call_text, parse_json_output
from app.llm.outputs import JudgeVerdict
from app.llm.prompts import judge_prompt
from app.schemas import Result


@dataclass(frozen=True)
class TriadScores:
    context_relevance: float
    groundedness: float
    answer_relevance: float


@dataclass(frozen=True)
class TriadThresholds:
    context_relevance: float = 0.7
    groundedness: float = 0.8
    answer_relevance: float = 0.7


@dataclass(frozen=True)
class TriadReport:
    scores: TriadScores
    failed: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.failed


# name -> (task tag, what the judge scores)
JUDGES: dict[str, tuple[str, str]] = {
    "context_relevance": (
        "judge_context_relevance",
        "Score how relevant the retrieved context is to the question.",
    ),
    "groundedness": (
        "judge_groundedness",
        "Score how fully every claim in the answer is supported by the context.",
    ),
    "answer_relevance": (
        "judge_answer_relevance",
        "Score how directly the answer addresses the question.",
    ),
}


def _judge(model: BaseChatModel, tag: str, criterion: str, question: str,
           contexts: list[str], answer: str) -> float:
    raw = call_text(model, judge_prompt(tag, criterion, question, contexts, answer))
    verdict = parse_json_output(raw, JudgeVerdict)
    return verdict.score if verdict is not None else 0.0


def evaluate_triad(question: str, contexts: list[str], answer: str, model: BaseChatModel) -> TriadScores:
    scores = {
        name: _judge(model, tag, criterion, question, contexts, answer)
        for name, (tag, criterion) in JUDGES.items()
    }
    return TriadScores(**scores)


def aggregate(scores: TriadScores, thresholds: TriadThresholds | None = None) -> TriadReport:
    """A score equal to its threshold passes. Any score below its threshold fails and is named."""
    limits = thresholds or TriadThresholds()
    failed = tuple(name for name in JUDGES if getattr(scores, name) < getattr(limits, name))
    return TriadReport(scores=scores, failed=failed)


def verdict(result: Result, report: TriadReport) -> tuple[str, ...]:
    """Every failed check: the failing judges, then "citations" when the citation gate fails,
    then "figures" when a number in the answer is in no context (the figure gate, DESIGN section 8)."""
    gates = (() if result.citations_valid else ("citations",)) + (
        ("figures",) if result.unsupported_figures else ()
    )
    return report.failed + gates
