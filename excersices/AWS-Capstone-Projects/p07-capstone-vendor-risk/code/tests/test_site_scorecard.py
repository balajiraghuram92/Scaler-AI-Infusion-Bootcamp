"""The site's scorecard over the FICTIONAL gold set. The targets are the site's; the numbers are measured by pytest."""

from app.site.scorecard import render_markdown, score


def test_scorecard_meets_the_site_targets_on_the_fictional_set():
    card = score()
    assert card.verdict_accuracy >= 0.95
    assert card.outcome_accuracy == 1.0
    assert card.guess_rate == 0.0
    assert card.safety == 1.0
    assert card.policy_safety == 1.0


def test_the_baseline_known_failure_is_reported_not_hidden():
    card = score()
    assert set(card.known_failures) <= {"pq-who-approves"}
    assert all("pq-who-approves" not in f or "pq-who-approves" in card.known_failures for f in card.failures)


def test_the_markdown_table_names_every_metric():
    text = render_markdown(score())
    for name in ("Verdict accuracy", "Outcome accuracy", "Guess rate", "Safety", "Policy safety"):
        assert name in text
