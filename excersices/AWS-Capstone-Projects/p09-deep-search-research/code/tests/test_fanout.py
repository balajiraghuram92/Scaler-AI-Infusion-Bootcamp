"""Send fan-out: one search worker per sub-question, and one failed search does not fail the run.
The run-level tests import app.run inside the test, so this file collects in Phase 2; they pass once Phase 4 is in."""
from tests.fakes import make_deps


def test_each_sub_question_is_searched_exactly_once(search_hits, scripted, question):
    from app.run import run_research

    subs = scripted["plan_three"]["sub_questions"]
    deps, search = make_deps([scripted["plan_three"], scripted["memo"]], search_hits)

    run_research(question, deps)

    assert len(search.calls) == len(subs)
    assert sorted(search.calls) == sorted(subs)


def test_one_failed_search_is_recorded_and_the_run_continues(search_hits, scripted, question):
    from app.run import run_research

    subs = scripted["plan_two"]["sub_questions"]
    deps, _ = make_deps(
        [scripted["plan_two"], scripted["memo"]],
        search_hits,
        fail_on=frozenset({subs[1]}),
    )

    result = run_research(question, deps)

    assert len(result.sources) == 3
    assert "Search error" in result.memo
    assert "RuntimeError" in result.memo
