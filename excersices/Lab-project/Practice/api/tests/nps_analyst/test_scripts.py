"""P8 milestone scripts (M0 nps_by_hand.py, M1 try_tools.py), offline on the fictional fixture."""

from bots.nps_analyst import nps_by_hand
from bots.nps_analyst import try_tools


def test_nps_by_hand_prints_the_fixture_numbers(capsys) -> None:
    nps_by_hand.main([])
    out = capsys.readouterr().out
    assert "Overall NPS +7.5 on 40 answers" in out
    assert "2026-07 NPS +40.0 on 15 answers" in out
    assert "2026-09 NPS -30.8 on 13 answers" in out


def test_try_tools_runs_every_tool_without_an_error(capsys) -> None:
    try_tools.main()
    out = capsys.readouterr().out
    assert "[ok] get_nps_overview" in out
    assert "[ok] rank_fixes" in out
    assert "[ERROR]" not in out
