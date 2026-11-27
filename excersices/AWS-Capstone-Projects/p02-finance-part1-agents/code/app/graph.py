"""StateGraph wiring. Nodes stay thin; the logic lives in agents/ and finance/."""

from pathlib import Path
from typing import Any

from langchain_core.runnables import Runnable, RunnableConfig
from langgraph.graph import END, START, StateGraph

from app.agents.journal import write_journal
from app.agents.news_loop import evaluate_news, route_after_eval, write_news
from app.agents.ratio_lookup import ratio_lookups
from app.agents.summariser import summarise_call
from app.agents.trade_call import bear_analyst, bull_analyst, portfolio_manager
from app.core.identity import user_id_from_config
from app.finance.fixtures_io import load_news, load_statements, load_transcript
from app.finance.guards import check_not_restricted, check_ticker
from app.finance.ratios import compute_all, to_state_form
from app.finance.schemas import Statements
from app.market.base import MarketDataError, MarketDataSource
from app.memory.store import EpisodicStore
from app.state import CallState


def load_company(
    state: CallState,
    config: RunnableConfig,
    *,
    data_dir: Path,
    market: MarketDataSource,
    store: EpisodicStore,
    restricted: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    user_id = user_id_from_config(config)  # first: no data is read for a request without a user
    ticker = check_not_restricted(check_ticker(state["ticker"]), restricted)  # input and tool guardrails
    if "as_of" not in state:
        raise ValueError("as_of is required (YYYY-MM-DD); the news window and the memo date depend on it")
    statements = load_statements(data_dir)
    if ticker != statements.ticker:
        raise ValueError(f"no statements for {ticker}; the fixture covers {statements.ticker}")
    warnings: list[str] = []
    price = None
    try:
        price = market.latest_price(ticker).model_dump(mode="json")
    except MarketDataError as exc:
        warnings.append(f"price unavailable: {exc}")
    return {
        "statements": statements.model_dump(mode="json"),
        "transcript": load_transcript(data_dir),
        "news": [item.model_dump(mode="json") for item in load_news(data_dir)],
        "price": price,
        "recalled_notes": store.recent(user_id, limit=3),
        "warnings": warnings,
    }


def compute_ratios_node(state: CallState) -> dict[str, Any]:
    statements = Statements.model_validate(state["statements"])
    ratios = to_state_form(compute_all(statements))
    if not ratios:  # task guardrail: an empty result stops the run rather than feeding empty facts to the model
        raise ValueError("no ratios could be computed from the statements")
    return {"ratios": ratios}


def write_memory(state: CallState, config: RunnableConfig, *, store: EpisodicStore) -> dict[str, Any]:
    user_id = user_id_from_config(config)
    call = state.get("trade_call", {})
    points = state.get("journal", {}).get("key_points") or ["no journal"]
    note = (
        f"{state['ticker']}: stance {call.get('stance', 'n/a')}; "
        f"key risk: {call.get('key_risk', 'n/a')}; lesson: {points[0]}"
    )
    store.put(user_id, note)
    return {}


def build_graph(
    *,
    llm: Runnable,
    market: MarketDataSource,
    store: EpisodicStore,
    data_dir: Path,
    pm_vote_paths: int = 0,
    restricted: frozenset[str] = frozenset(),
):
    """Build the compiled graph. Tests pass a scripted LLM; the CLI passes get_llm().

    `pm_vote_paths` > 0 turns on the stance vote (off by default). `restricted` is the bank's ticker list (empty by
    default, DESIGN open question 9). Every node is a named function, so a traceback names the step that failed.
    """
    builder = StateGraph(CallState)

    def load(state: CallState, config: RunnableConfig) -> dict[str, Any]:
        return load_company(state, config, data_dir=data_dir, market=market, store=store, restricted=restricted)

    def remember(state: CallState, config: RunnableConfig) -> dict[str, Any]:
        return write_memory(state, config, store=store)

    def look_up_ratios(state: CallState) -> dict[str, Any]:
        return ratio_lookups(state, llm=llm)

    def summarise(state: CallState) -> dict[str, Any]:
        return summarise_call(state, llm=llm)

    def draft_news(state: CallState) -> dict[str, Any]:
        return write_news(state, llm=llm)

    def review_news(state: CallState) -> dict[str, Any]:
        return evaluate_news(state, llm=llm)

    def bull(state: CallState) -> dict[str, Any]:
        return bull_analyst(state, llm=llm)

    def bear(state: CallState) -> dict[str, Any]:
        return bear_analyst(state, llm=llm)

    def pm(state: CallState) -> dict[str, Any]:
        return portfolio_manager(state, llm=llm, vote_paths=pm_vote_paths)

    def journal(state: CallState) -> dict[str, Any]:
        return write_journal(state, llm=llm)

    builder.add_node("load_company", load)
    builder.add_node("compute_ratios", compute_ratios_node)
    builder.add_node("ratio_lookups", look_up_ratios)
    builder.add_node("summarise_call", summarise)
    builder.add_node("write_news", draft_news)
    builder.add_node("evaluate_news", review_news)
    builder.add_node("bull_analyst", bull)
    builder.add_node("bear_analyst", bear)
    builder.add_node("portfolio_manager", pm)
    builder.add_node("write_journal", journal)
    builder.add_node("write_memory", remember)

    builder.add_edge(START, "load_company")
    builder.add_edge("load_company", "compute_ratios")
    builder.add_edge("compute_ratios", "ratio_lookups")
    builder.add_edge("ratio_lookups", "summarise_call")
    builder.add_edge("summarise_call", "write_news")
    builder.add_edge("write_news", "evaluate_news")
    builder.add_conditional_edges("evaluate_news", route_after_eval, ["write_news", "bull_analyst"])
    builder.add_edge("bull_analyst", "bear_analyst")
    builder.add_edge("bear_analyst", "portfolio_manager")
    builder.add_edge("portfolio_manager", "write_journal")
    builder.add_edge("write_journal", "write_memory")
    builder.add_edge("write_memory", END)
    return builder.compile()
