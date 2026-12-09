"""Prompt contracts: each prompt names its role, asks for the right shape, and carries the facts it needs."""

from decimal import Decimal

from bots.finance_agent.finance.prompts import (
    analyst_prompt,
    evaluator_prompt,
    format_ratios,
    journal_prompt,
    pm_prompt,
    ratio_step_prompt,
    rebalance_prompt,
    summary_prompt,
    writer_prompt,
)

RATIOS = {"FY2025": {"roe": "0.1167", "current_ratio": "1.1000"}, "FY2024": {"roe": "0.1200"}}
NEWS = [{"id": "N1", "date": "2026-11-18", "headline": "Lease signed", "text": "A new hub."}]


def test_json_prompts_name_their_role_and_ask_for_json_only():
    prompts = {
        "summariser": summary_prompt("transcript text", "2026-11-20"),
        "news writer": writer_prompt(NEWS, format_ratios(RATIOS), [], ""),
        "evaluator": evaluator_prompt("draft", "news", "transcript", format_ratios(RATIOS)),
        "portfolio manager": pm_prompt("HOLD", format_ratios(RATIOS), "bull", "bear", []),
        "ratio lookup": ratio_step_prompt(RATIOS, []),
        "journal writer": journal_prompt("run facts"),
    }
    for role, text in prompts.items():
        assert text.startswith(f"ROLE: {role}"), role
        assert "Reply with JSON only" in text, role


def test_evaluator_prompt_lists_the_three_rubric_checks():
    text = evaluator_prompt("draft", "news", "transcript", "ratios")
    for check in ("accurate", "covers_guidance", "no_invented_numbers"):
        assert f"{check} = " in text


def test_writer_prompt_carries_news_ids_and_feedback():
    text = writer_prompt(NEWS, format_ratios(RATIOS), ["old bullet"], "Mention the outlook.")
    assert "[N1] 2026-11-18 Lease signed" in text
    assert "old bullet" in text
    assert "Review feedback to fix: Mention the outlook." in text


def test_pm_prompt_states_the_fixed_stance_and_the_notes():
    text = pm_prompt("HOLD", format_ratios(RATIOS), "bull", "bear", ["BHLX: earlier run"])
    assert "set the stance to HOLD" in text
    assert "BHLX: earlier run" in text


def test_analyst_prompt_asks_for_plain_text():
    text = analyst_prompt("bear", "facts here")
    assert text.startswith("ROLE: bear analyst.")
    assert "no JSON" in text


def test_ratio_step_prompt_lists_names_and_years_but_no_values():
    text = ratio_step_prompt(RATIOS, ["roe FY2025 = 0.1167"])
    assert "RATIO NAMES: current_ratio, roe" in text
    assert "YEARS: FY2024, FY2025" in text
    assert "LOOKUPS SO FAR:\nroe FY2025 = 0.1167" in text
    assert "1.1000" not in text  # values come only from the tool, never from the prompt


def test_format_ratios_is_sorted_by_year():
    assert format_ratios(RATIOS) == "FY2024: roe 0.1200\nFY2025: roe 0.1167, current_ratio 1.1000"


def test_summary_prompt_states_the_as_of_date_and_the_figures_contract():
    text = summary_prompt("transcript text", "2026-11-20")
    assert "AS OF: 2026-11-20" in text
    assert '"revenue_usd_millions": number' in text


def test_rebalance_prompt_pastes_the_history_and_the_violations():
    history = [{"role": "user", "content": "70/20/10 now"}, {"role": "assistant", "content": "Cut equity."}]
    text = rebalance_prompt(history, "Go to 50/35/15", {"Technology": Decimal("40")}, ["Technology is 40 percent"])
    assert text.startswith("ROLE: rebalancing assistant.")
    assert 'user: """70/20/10 now"""' in text
    assert "RULE VIOLATIONS: Technology is 40 percent" in text
    assert "CLIENT SAYS: Go to 50/35/15" in text
