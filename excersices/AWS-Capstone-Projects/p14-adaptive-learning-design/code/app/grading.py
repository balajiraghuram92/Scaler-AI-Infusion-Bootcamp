"""Exact grading. A deterministic check on the server decides right or wrong. No LLM is involved.

The LLM may write feedback (feedback.py), but it never decides the verdict, because a model
that guesses on a correct answer is a terrible experience for a learner.
"""


def normalise(text: str) -> str:
    """Case, inner spaces and edge punctuation do not count: 'Went.' matches 'went'."""
    return " ".join(text.casefold().split()).strip(" .!?;:,")


def is_correct(answer_key: str, learner_answer: str) -> bool:
    if not learner_answer.strip():
        return False
    return normalise(learner_answer) == normalise(answer_key)
