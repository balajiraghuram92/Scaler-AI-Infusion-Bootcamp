"""M1: call every deterministic tool directly, no LLM. Numbers must agree with nps_by_hand.py (M0)."""

from typing import Any

from bots.nps_analyst.tools.risk import find_score_comment_mismatches, get_callback_list, get_revenue_at_risk
from bots.nps_analyst.tools.survey import get_nps_by_segment, get_nps_overview
from bots.nps_analyst.tools.themes import get_comment_themes
from bots.nps_analyst.tools.whatif import rank_fixes


def show(name: str, result: dict[str, Any]) -> None:
    """Print tool status and returned payload."""
    status = "ERROR" if "error" in result else "ok"
    print(f"[{status}] {name}: {result}")


def main() -> None:
    """Run all P3 analytical tools against NPS_SURVEY_PATH."""
    show("get_nps_overview", get_nps_overview())
    show("get_nps_by_segment(channel, Sep)", get_nps_by_segment("channel", month="2026-09"))
    show("get_comment_themes(detractor)", get_comment_themes(group="detractor", top_n=5))
    show("get_revenue_at_risk(house)", get_revenue_at_risk())
    show("get_revenue_at_risk(product)", get_revenue_at_risk(group_by="product"))
    show("find_score_comment_mismatches", find_score_comment_mismatches())
    show("get_callback_list(10)", get_callback_list(limit=10))
    show("rank_fixes", rank_fixes())


if __name__ == "__main__":
    main()
