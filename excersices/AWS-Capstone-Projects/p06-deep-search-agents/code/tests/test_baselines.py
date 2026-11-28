"""P7. Baselines: naive search and basic RAG score lower than the agent on the same fixture, for the reasons in the design."""
import asyncio

from app.evals.baselines import basic_rag, naive_search
from app.evals.scorecard import field_accuracy
from tests.fakes import make_deps


def test_naive_search_reads_only_the_top_hit_and_scores_one_in_five(brief, gold):
    values = asyncio.run(naive_search(make_deps(), brief))
    assert values["ceo"] == "rohit mehra"  # the 2023 founder letter ranks first
    assert values["uptime"] == "99.95%"  # it answers where the gold is unresolved
    assert field_accuracy(values, gold) == 0.2


def test_basic_rag_takes_the_most_frequent_value_of_three_hits(brief, gold):
    values = asyncio.run(basic_rag(make_deps(), brief))
    assert values["ceo"] == "ananya rao"  # two of three hits agree
    assert values["fee_rate"] == "1.8%"  # three different values; the first hit wins the tie
    assert field_accuracy(values, gold) == 0.4


def test_the_agent_beats_both_baselines(brief, gold):
    from app.evals.scorecard import score_run
    from app.run import run_research

    agent = score_run(asyncio.run(run_research(brief, make_deps())), gold).field_accuracy
    assert agent > field_accuracy(asyncio.run(basic_rag(make_deps(), brief)), gold)
