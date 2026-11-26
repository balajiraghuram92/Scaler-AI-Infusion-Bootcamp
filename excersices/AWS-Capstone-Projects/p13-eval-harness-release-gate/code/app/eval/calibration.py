"""Check the judge against labelled rationales before trusting its scores. Agreement is a rate, not a p-value."""
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from app.eval.judge import judge_rationale
from app.eval.models import LabelledRationale

MIN_AGREEMENT = 0.8


class CalibrationResult(BaseModel):
    samples: int
    agreement: float
    disagreements: list[str]
    passed: bool


def calibrate(
    llm: BaseChatModel,
    samples: list[LabelledRationale],
    *,
    min_agreement: float = MIN_AGREEMENT,
) -> CalibrationResult:
    if not samples:
        raise ValueError("calibration needs at least one labelled sample")
    agree = 0
    disagreements: list[str] = []
    for index, sample in enumerate(samples, start=1):
        verdict = judge_rationale(llm, sample.rationale, sample.facts)
        judged_good = verdict is not None and verdict.passes
        if judged_good == (sample.human_label == "good"):
            agree += 1
        else:
            disagreements.append(f"sample {index}: human={sample.human_label}, judge_passes={judged_good}")
    agreement = round(agree / len(samples), 4)
    return CalibrationResult(
        samples=len(samples),
        agreement=agreement,
        disagreements=disagreements,
        passed=agreement >= min_agreement,
    )
