"""Phase 10: exact grading on the server, the tool-call feedback path, and the quiz endpoints.

The verdict comes from grading.is_correct. The LLM may only write the words, and its line is replaced
by a fallback if it skips the tool or would reveal the answer key.
"""

import pytest

from app.feedback import write_feedback
from app.grading import is_correct, normalise
from app.llm_gateway import LlmGateway, Provider
from app.resilience import CircuitBreaker
from tests.fakes import FailingLLM, ScriptedToolLLM, script
from tests.helpers import publish, seed_quiz

ASHA = {"X-User-Id": "learner-asha"}


def _gateway(llm):
    async def no_sleep(_s):
        return None

    return LlmGateway({"primary": Provider("primary", llm, CircuitBreaker())}, attempts=1, sleep=no_sleep)


def test_normalise_ignores_case_spacing_and_edge_punctuation():
    assert normalise("  Went. ") == "went"
    assert is_correct("went", "WENT") is True
    assert is_correct("went", "gone") is False
    assert is_correct("went", "   ") is False


async def test_tool_call_path_uses_the_server_verdict_not_the_model_guess():
    # the model asks for the tool, then writes a line. It also tries to pass an argument: ignored.
    llm = ScriptedToolLLM(
        messages=script(
            _tool_call('{"question_id": "Q-OTHER"}'),
            "Nice effort, keep going.",
        )
    )
    result = await write_feedback(_gateway(llm), "Question: x", is_correct=False, answer_key="went")
    assert result.source == "llm" and result.text == "Nice effort, keep going."


async def test_no_tool_call_uses_the_fallback_line():
    llm = ScriptedToolLLM(messages=script("Great job!"))
    result = await write_feedback(_gateway(llm), "Question: x", is_correct=True, answer_key="went")
    assert result.source == "fallback"


async def test_a_line_that_reveals_the_answer_is_replaced():
    llm = ScriptedToolLLM(messages=script(_tool_call("{}"), "The answer is went, try again."))
    result = await write_feedback(_gateway(llm), "Question: x", is_correct=False, answer_key="went")
    assert result.source == "fallback" and "went" not in result.text


async def test_gateway_down_uses_the_fallback_line():
    llm = FailingLLM(responses=["x"], error=TimeoutError("down"))
    result = await write_feedback(_gateway(llm), "Question: x", is_correct=True, answer_key="went")
    assert result.source == "fallback"


def _tool_call(args: str):
    from langchain_core.messages import AIMessage

    return AIMessage(content="", tool_calls=[{"name": "check_answer", "args": {}, "id": "call_1"}])


async def test_quiz_list_has_no_answer_key(client, container):
    await publish(client, "L-001", "beginner")
    seed_quiz(container.session_factory)
    response = await client.get("/lessons/L-001/quiz", headers=ASHA)
    assert response.status_code == 200
    items = response.json()
    assert {i["question_id"] for i in items} == {"Q-001", "Q-002"}
    assert all("answer" not in i for i in items)
    # 5/6 is the correct answer, so it must appear once, as a choice. The key itself is not a field.
    q1 = next(i for i in items if i["question_id"] == "Q-001")
    assert q1["choices"].count("5/6") == 1
    assert "answer" not in response.text


async def test_quiz_is_hidden_until_the_lesson_is_approved(client, container):
    seed_quiz(container.session_factory)
    response = await client.get("/lessons/L-001/quiz", headers=ASHA)
    assert response.status_code == 404


async def test_answer_is_graded_on_the_server_and_recorded_as_progress(client, container):
    await publish(client, "L-001", "beginner")
    seed_quiz(container.session_factory)
    right = await client.post("/lessons/L-001/quiz/Q-001/answer", headers=ASHA, json={"answer": " 5/6. "})
    assert right.status_code == 200
    assert right.json()["is_correct"] is True
    wrong = await client.post("/lessons/L-001/quiz/Q-002/answer", headers=ASHA, json={"answer": "24"})
    assert wrong.json()["is_correct"] is False
    from sqlalchemy import select

    from app.models import ProgressEvent

    with container.session_factory() as s:
        kinds = sorted(s.scalars(select(ProgressEvent.event_type).where(ProgressEvent.learner_id == "learner-asha")))
    assert kinds == ["quiz_failed", "quiz_passed"]


async def test_answer_to_a_question_from_another_lesson_is_404(client, container):
    await publish(client, "L-001", "beginner")
    seed_quiz(container.session_factory)
    response = await client.post("/lessons/L-001/quiz/Q-003/answer", headers=ASHA, json={"answer": "2"})
    assert response.status_code == 404

