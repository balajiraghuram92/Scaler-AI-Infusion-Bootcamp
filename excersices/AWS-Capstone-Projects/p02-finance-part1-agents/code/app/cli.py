"""Command line: python -m app.cli --user-id <id> --ticker BHLX [--as-of 2026-11-20]

Uses the stub price source and the LLM configured in .env. Offline tests never call this module.
The default as-of date matches the fictional news fixture (dated 10 to 19 Nov 2026); for live news pass today's date.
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
DEFAULT_AS_OF = "2026-11-20"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Earnings-call summary and three-agent trade call (fictional data).")
    parser.add_argument("--user-id", required=True, help="client id, passed as config['configurable']['user_id']")
    parser.add_argument("--ticker", default="BHLX")
    parser.add_argument("--as-of", default=DEFAULT_AS_OF, help="YYYY-MM-DD; the news window ends on this date")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--max-tokens", type=int, default=400)
    parser.add_argument("--pm-votes", type=int, default=0, help="self-consistency paths for the PM stance (0 = off)")
    args = parser.parse_args(argv)

    graph = build_graph(
        llm=get_llm(max_tokens=args.max_tokens),
        market=StubMarketSource(load_price(args.data_dir)),
        store=InMemoryEpisodicStore(),  # one process only: notes do not survive a new CLI run
        data_dir=args.data_dir,
        pm_vote_paths=args.pm_votes,
    )
    result = graph.invoke(
        {"ticker": args.ticker, "as_of": args.as_of},
        config={"configurable": {"user_id": args.user_id}},
    )
    print(build_memo(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
