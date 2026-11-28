"""The .nova/ run folder (27 Nov pass): one JSON file per Nova round, inside the article folder. Offline."""

from __future__ import annotations

import asyncio
import json

import pytest

from app.graph import run_blog
from app.tools.files import NOVA_DIR, nova_folder, record_round
from tests.fakes import DRAFT_CITED, PLAN_1, PLAN_2, PLAN_3, REVIEW_PASS, TOPIC, load_brief, make_deps


def test_record_round_writes_the_query_and_the_kept_urls(tmp_path):
    path = record_round(tmp_path, 2, "basin rainfall reports 2026", ["https://a.example/1"])
    assert path == tmp_path / NOVA_DIR / "round_02.json"
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "round": 2, "query": "basin rainfall reports 2026", "kept": ["https://a.example/1"],
    }


def test_nova_folder_is_created_inside_the_article_folder(tmp_path):
    folder = nova_folder(tmp_path)
    assert folder == (tmp_path / NOVA_DIR).resolve()
    assert folder.is_dir()


def test_round_numbers_start_at_one(tmp_path):
    with pytest.raises(ValueError, match="start at 1"):
        record_round(tmp_path, 0, "q", [])


def test_a_full_run_leaves_one_file_per_round(tmp_path):
    deps, _, _ = make_deps([PLAN_1, PLAN_2, PLAN_3, DRAFT_CITED, REVIEW_PASS], article_dir=tmp_path)
    asyncio.run(run_blog(deps, TOPIC, load_brief()))
    rounds = sorted(path.name for path in (tmp_path / NOVA_DIR).glob("round_*.json"))
    assert rounds == ["round_01.json", "round_02.json", "round_03.json"]
    first = json.loads((tmp_path / NOVA_DIR / "round_01.json").read_text(encoding="utf-8"))
    assert first["query"] == json.loads(PLAN_1)["query"]
