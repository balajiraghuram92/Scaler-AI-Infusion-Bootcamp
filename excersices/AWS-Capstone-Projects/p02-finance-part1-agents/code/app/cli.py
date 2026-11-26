"""Command line: python -m app.cli --user-id <id> --ticker BHLX

Uses the stub price source and the LLM configured in .env. Offline tests never call this module.
"""

import argparse
from pathlib import Path

from app.core.llminfo import get_llm
from app.finance.fixtures_io import load_price
from app.graph import build_graph
from app.market.stub_source import StubMarketSource
from app.memo import build_memo
from app.memory.store import InMemoryEpisodicStore

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "tests" / "fixtures"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Earnings-call summary and three-agent trade call (fictional data).")
    parser.add_argument("--user-id", required=True, help="client id, passed as config['configurable']['user_id']")
    parser.add_argument("--ticker", default="BHLX")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--max-tokens", type=int, default=400)
    args = parser.parse_args(argv)

    graph = build_graph(
        llm=get_llm(max_tokens=args.max_tokens),
        market=StubMarketSource(load_price(args.data_dir)),
        store=InMemoryEpisodicStore(),  # one process only: notes do not survive a new CLI run
        data_dir=args.data_dir,
    )
    result = graph.invoke({"ticker": args.ticker}, config={"configurable": {"user_id": args.user_id}})
    print(build_memo(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
