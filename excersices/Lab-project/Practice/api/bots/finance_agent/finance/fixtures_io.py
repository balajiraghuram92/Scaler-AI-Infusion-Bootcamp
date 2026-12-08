"""Loads the fictional company fixtures. The data folder is passed in; nothing is hard-coded here."""

import json
from pathlib import Path

from bots.finance_agent.finance.schemas import NewsItem, Statements
from bots.finance_agent.market.base import PriceQuote

STATEMENTS_FILE = "blue_harbor_statements.json"
TRANSCRIPT_FILE = "blue_harbor_call.txt"
NEWS_FILE = "blue_harbor_news.json"
PRICE_FILE = "blue_harbor_price.json"


def load_statements(data_dir: Path) -> Statements:
    return Statements.model_validate_json((data_dir / STATEMENTS_FILE).read_text(encoding="utf-8"))


def load_transcript(data_dir: Path) -> str:
    return (data_dir / TRANSCRIPT_FILE).read_text(encoding="utf-8")


def load_news(data_dir: Path) -> list[NewsItem]:
    raw = json.loads((data_dir / NEWS_FILE).read_text(encoding="utf-8"))
    return [NewsItem.model_validate(item) for item in raw]


def load_price(data_dir: Path) -> PriceQuote:
    return PriceQuote.model_validate_json((data_dir / PRICE_FILE).read_text(encoding="utf-8"))
