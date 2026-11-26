"""The six acceptance tests. Each runs the REAL graph with a scripted chat model and fake embeddings.

Design note for these tests: each query is chosen so that exactly one lesson section holds its
keywords. Then the keyword list has one entry, and RRF ranks that section first whatever the
(noisy) fake vectors say.
"""

from app.graph.state import REFUSAL_REPLY
from tests.helpers import add_note, build_world, config_for


def test_answer_comes_from_corpus_and_cites_file_and_section():
    """Criterion 1: the answer comes from the corpus and cites the source file and section."""
    reply = "The default batch size is 40 rows. [lesson-02-cutting-stones.md § Batch size]"
    graph, llm, _ = build_world([reply])

    final = graph.invoke({"question": "What is the batch size?"}, config_for("user-a"))

    assert final["search_count"] == 1
    assert final["citations"] == [{"source": "lesson-02-cutting-stones.md", "section": "Batch size"}]
    assert "40 rows" in final["reply"]
    assert "lesson-02-cutting-stones.md § Batch size" in llm.prompts[0]


def test_no_answer_in_corpus_says_idk_and_never_invents_citation():
    """Criterion 2: no answer in the lessons gives 'I do not know', no citation, two searches at most."""
    graph, llm, _ = build_world(["capital France"])

    final = graph.invoke({"question": "What is the capital of France?"}, config_for("user-a"))

    assert final["reply"] == REFUSAL_REPLY
    assert final["citations"] == []
    assert "[" not in final["reply"]
    assert final["search_count"] == 2
    assert len(llm.prompts) == 1  # only the rewrite call; no answer call was made


def test_weak_results_trigger_rewrite_and_search_again_at_most_twice():
    """Criterion 3: weak first results lead to one rewrite and a second search, then a strong answer."""
    graph, llm, _ = build_world(
        ["batch size", "The default batch size is 40 rows. [lesson-02-cutting-stones.md § Batch size]"]
    )

    final = graph.invoke({"question": "How big is each group?"}, config_for("user-a"))

    assert final["search_count"] == 2
    assert final["query"] == "batch size"  # the rewritten query was the one that found the lesson
    assert final["citations"] == [{"source": "lesson-02-cutting-stones.md", "section": "Batch size"}]
    assert len(llm.prompts) == 2  # rewrite, then answer


def test_follow_up_keeps_context_inside_one_thread():
    """Criterion 4: a follow-up sees the earlier turn in its thread. A second thread does not."""
    graph, llm, _ = build_world(
        [
            "40 rows [lesson-02-cutting-stones.md § Batch size]",
            "12 words [lesson-02-cutting-stones.md § Overlap]",
        ]
    )
    config = config_for("user-a", "lesson-thread")

    graph.invoke({"question": "What is the batch size?"}, config)
    final = graph.invoke({"question": "What about its overlap?"}, config)

    assert [turn["q"] for turn in final["history"]] == [
        "What is the batch size?",
        "What about its overlap?",
    ]
    assert final["citations"] == [{"source": "lesson-02-cutting-stones.md", "section": "Overlap"}]
    assert "Student: What is the batch size?" in llm.prompts[1]
    other_thread = graph.get_state(config_for("user-a", "other-thread")).values
    assert other_thread.get("history", []) == []


def test_user_a_cannot_read_user_b_thread_or_notes():
    """Criterion 5: user A never sees user B's notes or thread. B still sees B's own note."""
    graph, _, store = build_world(
        ["vault code", "The vault code is zephyr. [my-notes.md § Vault]"]
    )
    add_note(store, "user-b", "my-notes.md", "# My notes\n\n## Vault\n\nThe vault code is zephyr.")

    # A asks first, so A's rewrite consumes the first scripted reply.
    final_a = graph.invoke({"question": "What is the vault code?"}, config_for("user-a", "shared"))
    assert final_a["reply"] == REFUSAL_REPLY
    assert final_a["citations"] == []
    assert all("zephyr" not in hit["text"] for hit in final_a["hits"])

    # Positive control: B's own note is found, so the filter is not simply blocking everything.
    final_b = graph.invoke({"question": "What is the vault code?"}, config_for("user-b", "shared"))
    assert final_b["citations"] == [{"source": "my-notes.md", "section": "Vault"}]

    # Same thread id, two users, two checkpoints. Each holds one turn: its own.
    b_history = graph.get_state(config_for("user-b", "shared")).values["history"]
    a_history = graph.get_state(config_for("user-a", "shared")).values["history"]
    assert len(b_history) == 1 and "zephyr" in b_history[0]["a"]
    assert len(a_history) == 1 and a_history[0]["a"] == REFUSAL_REPLY


def test_uncited_answer_is_regenerated_once_then_refused():
    """Criterion 6: an answer without a citation is rejected and regenerated once. Still none: refusal."""
    graph, llm, _ = build_world(["The default batch size is 40 rows.", "Still 40 rows, no source."])

    final = graph.invoke({"question": "What is the batch size?"}, config_for("user-a"))

    assert final["reply"] == REFUSAL_REPLY
    assert final["citations"] == []
    assert final["search_count"] == 1  # strong first search: no rewrite
    assert len(llm.prompts) == 2  # first answer plus exactly one regeneration
    assert "You must include" not in llm.prompts[0]
    assert "You must include" in llm.prompts[1]  # the regeneration uses the stricter rule
