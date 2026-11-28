"""M1: call every tool directly, no LLM. The numbers must agree with nps_by_hand.py (M0).

Run from code/: python try_tools.py   (NPS_SURVEY_PATH must point at the CSV)
A tool that returns {"error": ...} is printed as an error, so a bad path shows up here first.
"""

from typing import Any

from app.tools.risk import find_score_comment_mismatches, get_callback_list, get_revenue_at_risk
from app.tools.survey import get_nps_by_segment, get_nps_overview
from app.tools.themes import get_comment_themes
from app.tools.whatif import rank_fixes


def show(name: str, result: dict[str, Any]) -> None:
    status = "ERROR" if "error" in result else "ok"
    print(f"[{status}] {name}: {result}")


def main() -> None:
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
