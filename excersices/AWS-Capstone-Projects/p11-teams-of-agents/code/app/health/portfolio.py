"""Portfolio run (site Section 7.5 extension): one pipeline per company, all at the same time.

return_exceptions=True keeps one failure from cancelling the others. The guard already turns most failures into a
status, so the exception branch is the last line of defence.
"""

import asyncio
from typing import Any


async def analyze_portfolio(graph: Any, tickers: list[str], actor: str) -> list[Any]:
    config = {"configurable": {"user_id": actor}}

    async def one(ticker: str) -> dict[str, Any]:
        return await graph.ainvoke({"ticker": ticker, "revisions": 0, "audit": []}, config)

    return await asyncio.gather(*[one(t) for t in tickers], return_exceptions=True)
