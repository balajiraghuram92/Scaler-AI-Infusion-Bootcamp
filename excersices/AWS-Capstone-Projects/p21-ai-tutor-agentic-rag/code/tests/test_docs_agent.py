"""Phase S6 agent tests: parallel tool calls, the KB call cap, thread memory, selected sources. Offline."""

from app.agent.prompts import build_system_prompt
from tests.helpers_docs import answer_text, build_fixture_site, events_of, run_turn, text, tool_call, tool_calls


def test_a_comparison_makes_its_searches_in_one_parallel_step(tmp_path):
    replies = [
        tool_calls([
            ("retrieve_tutor_context", {"query": "SFTTrainer dataset format"}, "c1"),
            ("retrieve_tutor_context", {"query": "DPOTrainer chosen rejected"}, "c2"),
        ]),
        text("SFT learns from examples; DPO learns from preferences."),
    ]
    state, _ = build_fixture_site(tmp_path / "kb", replies)
    events = run_turn(state, "SFT vs DPO?", sources=["trl"])
    calls = events_of(events, "tool-call")
    assert len(calls) == 2
    first_result = next(i for i, e in enumerate(events) if e["type"] == "tool-result")
    last_call = max(i for i, e in enumerate(events) if e["type"] == "tool-call")
    assert last_call < first_result, "both searches are requested before either result comes back"
    assert "SFT learns" in answer_text(events)


def test_kb_command_calls_are_capped_per_question(tmp_path):
    replies = [tool_call("run_kb_command", {"command": "ls raw"}, f"k{i}") for i in range(9)]
    replies.append(text("Enough reading. Here is what I have."))
    state, _ = build_fixture_site(tmp_path / "kb", replies)
    events = run_turn(state, "List everything.", sources=["peft"])
    results = events_of(events, "tool-result")
    assert len(results) == 9
    assert any("limit" in r["preview"].lower() for r in results), "the ninth call must be refused"


def test_follow_up_in_one_thread_sees_the_earlier_question(tmp_path):
    replies = [text("A handoff passes the conversation to another agent."), text("Here is an example.")]
    state, model = build_fixture_site(tmp_path / "kb", replies)
    run_turn(state, "What is a handoff?", thread_id="same", sources=["openai_agents"])
    run_turn(state, "Show me a minimal example of that.", thread_id="same", sources=["openai_agents"])
    second_call_messages = model.seen[-1]
    assert any("What is a handoff?" in m for m in second_call_messages)


def test_another_thread_does_not_see_the_earlier_question(tmp_path):
    replies = [text("First answer."), text("Second answer.")]
    state, model = build_fixture_site(tmp_path / "kb", replies)
    run_turn(state, "What is a handoff?", thread_id="one", sources=["openai_agents"])
    run_turn(state, "Unrelated question", thread_id="two", sources=["openai_agents"])
    assert not any("What is a handoff?" in m for m in model.seen[-1])


def test_prompt_lists_only_the_selected_sources():
    prompt = build_system_prompt(("trl",))
    assert "raw/docs/trl/" in prompt
    assert "raw/docs/peft/" not in prompt


def test_prompt_forbids_local_path_citations_and_rejects_injection():
    prompt = build_system_prompt(("peft",))
    assert "Never cite a local path" in prompt
    assert "decline in one sentence" in prompt
