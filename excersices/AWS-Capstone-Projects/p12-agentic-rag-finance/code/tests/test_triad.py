"""RAG triad: plain-Python thresholds, and judges that fail closed."""

from app.evaluation.triad import TriadScores, TriadThresholds, aggregate, evaluate_triad
from tests.fakes import DEFAULT_RESPONSES, ScriptedChatModel


def test_scores_equal_to_their_thresholds_pass():
    report = aggregate(TriadScores(context_relevance=0.7, groundedness=0.8, answer_relevance=0.7))
    assert report.passed
    assert report.failed == ()


def test_one_score_just_below_its_threshold_fails_and_is_named():
    report = aggregate(TriadScores(context_relevance=0.95, groundedness=0.79, answer_relevance=0.99))
    assert not report.passed
    assert report.failed == ("groundedness",)


def test_each_judge_uses_its_own_threshold():
    report = aggregate(TriadScores(context_relevance=0.69, groundedness=0.8, answer_relevance=0.69))
    assert report.failed == ("context_relevance", "answer_relevance")


def test_custom_thresholds_are_respected():
    scores = TriadScores(context_relevance=0.5, groundedness=0.5, answer_relevance=0.5)
    assert aggregate(scores, TriadThresholds(0.5, 0.5, 0.5)).passed
    assert not aggregate(scores).passed


def test_three_judges_run_and_their_scores_come_back(case, model):
    scores = evaluate_triad(case.question, ["some context"], "some answer", model)
    assert scores == TriadScores(context_relevance=0.9, groundedness=0.9, answer_relevance=0.9)
    assert sorted(model.calls) == [
        "judge_answer_relevance",
        "judge_context_relevance",
        "judge_groundedness",
    ]


def test_unreadable_judge_output_scores_zero_and_fails(case):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "judge_groundedness": "looks fine to me"})
    scores = evaluate_triad(case.question, ["some context"], "some answer", model)
    assert scores.groundedness == 0.0
    assert "groundedness" in aggregate(scores).failed
