"""Check the judge against labelled rationales before trusting its scores. Agreement is the pass rule; kappa is reported.

Five samples cannot support a kappa claim. The site's bar is kappa at least 0.70 on 50 to 100 human labels (DESIGN section 9),
so kappa is printed here and not gated until a larger labelled set exists."""
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from app.eval.judge import judge_rationale
from app.eval.models import LabelledRationale
from app.eval.stats import cohen_kappa

MIN_AGREEMENT = 0.8


class CalibrationResult(BaseModel):
    samples: int
    agreement: float
    kappa: float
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
    human_labels: list[str] = []
    judge_labels: list[str] = []
    disagreements: list[str] = []
    for index, sample in enumerate(samples, start=1):
        verdict = judge_rationale(llm, sample.rationale, sample.facts)
        judged_good = verdict is not None and verdict.passes
        human_labels.append(sample.human_label)
        judge_labels.append("good" if judged_good else "bad")
        if judged_good == (sample.human_label == "good"):
            agree += 1
        else:
            disagreements.append(f"sample {index}: human={sample.human_label}, judge_passes={judged_good}")
    agreement = round(agree / len(samples), 4)
    return CalibrationResult(
        samples=len(samples),
        agreement=agreement,
        kappa=round(cohen_kappa(human_labels, judge_labels), 4),
        disagreements=disagreements,
        passed=agreement >= min_agreement,
    )
