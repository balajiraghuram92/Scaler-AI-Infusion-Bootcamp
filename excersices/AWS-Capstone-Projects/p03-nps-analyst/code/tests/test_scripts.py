"""P8 milestone scripts (M0 nps_by_hand.py, M1 try_tools.py), offline on the fictional fixture.

Both scripts read NPS_SURVEY_PATH, which the autouse fixture in conftest.py points at the 40-row fixture.
"""

import nps_by_hand
import try_tools


def test_nps_by_hand_prints_the_fixture_numbers(capsys):
    nps_by_hand.main([])
    out = capsys.readouterr().out
    assert "Overall NPS +7.5 on 40 answers" in out
    assert "2026-07 NPS +40.0 on 15 answers" in out
    assert "2026-09 NPS -30.8 on 13 answers" in out


def test_try_tools_runs_every_tool_without_an_error(capsys):
    try_tools.main()
    out = capsys.readouterr().out
    assert "[ok] get_nps_overview" in out
    assert "[ok] rank_fixes" in out
    assert "[ERROR]" not in out
