"""LangGraph supervisor routing user messages via Command(goto=...) to specialist subgraphs."""

import uuid
from collections.abc import Mapping
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command

from bots.agentic_rag.graph import build_agentic_rag_graph
from bots.assistant.schemas import BOT_TO_NODE, IntentDecision
from bots.claimsense.graph import build_claimsense_graph
from bots.claimsense.store import ClaimStore, InMemoryClaimStore
from bots.assistant.state import AssistantState
from bots.doc_rag.graph import build_doc_rag_graph
from bots.doc_rag.service import RagService
from bots.investment_committee.graph import build_committee_graph
from bots.investment_committee.store import CommitteeStore
from bots.nps_analyst.graph import build_graph as build_nps_graph
from bots.nps_analyst.store import RunStore
from bots.trip_buddy.graph import build_trip_graph

# PATCH-POINT SA3-b (threshold): Confidence floor below which the supervisor asks a clarifying question.
# Why: misrouting an ambiguous request into a heavy multi-agent/HITL workflow wastes tokens and confuses the user.
CONFIDENCE_THRESHOLD = 0.65

CLASSIFIER_PROMPT = (
    "ROLE:assistant_supervisor\n"
    "Classify the user's request into the single best specialist bot:\n"
    "- trip-buddy: travel planning, destinations, hotels, weather, trip bookings\n"
    "- nps-analyst: customer NPS scores, detractors, churn, revenue at risk, survey analytics\n"
    "- doc-rag: simple policy lookup, shipping, returns, warranty, size guide, FAQs\n"
    "- agentic-rag: complex multi-hop or ambiguous policy research needing query rewriting & grading\n"
    "- investment-committee: stock/company investment evaluation, BUY/PASS, risk limits, portfolio committee\n"
    "- claimsense: insurance claims assessment, policy coverage, fraud checks, payable calculation\n"
    "- clarify: request is ambiguous, greeting-only, or spans multiple unrelated domains\n"
    "User memories: {memories}\n"
    "Previous active bot: {active_bot}\n"
    "Message: {message}"
)


def classify_intent(
    llm: BaseChatModel,
    message: str,
    memories: list[str],
    active_bot: str = "",
) -> IntentDecision:
    prompt = CLASSIFIER_PROMPT.format(
        memories="; ".join(memories) if memories else "(none)",
        active_bot=active_bot or "(none)",
        message=message,
    )
    structured = llm.with_structured_output(IntentDecision)
    result = structured.invoke(prompt)
    if isinstance(result, IntentDecision):
        return result
    return IntentDecision.model_validate(result)


def build_assistant_graph(
    *,
    llm: BaseChatModel,
    nps_store: RunStore,
    rag_service: RagService,
    committee_store: CommitteeStore,
    claim_store: ClaimStore | None = None,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    store: BaseStore | None = None,
    subgraphs: Mapping[str, Any] | None = None,
):
    """Build the unified supervisor graph by mounting existing specialist graphs as subgraphs."""
    active_cp = checkpointer or MemorySaver()
    active_store = store or InMemoryStore()

    default_subgraphs = {
        "trip_buddy": build_trip_graph(checkpointer=active_cp, store=active_store),
        "nps_analyst": build_nps_graph(llm, nps_store, checkpointer=active_cp, store=active_store),
        "doc_rag": build_doc_rag_graph(rag_service, checkpointer=active_cp),
        "agentic_rag": build_agentic_rag_graph(rag_service=rag_service, llm=llm, checkpointer=active_cp),
        "investment_committee": build_committee_graph(llm, committee_store, checkpointer=active_cp),
        "claimsense": build_claimsense_graph(llm, claim_store or InMemoryClaimStore(), checkpointer=active_cp),
    }
    mounted = {**default_subgraphs, **dict(subgraphs)} if subgraphs is not None else default_subgraphs

    # PATCH-POINT SA3-a (router): Supervisor node using structured output + Command(goto=...).
    # Reads user_id strictly from RunnableConfig and per-user memory from ("assistant", user_id).
    async def supervise(state: AssistantState, config: RunnableConfig) -> Command[str]:
        configurable = config.get("configurable") or {}
        user_id = str(configurable.get("user_id") or "").strip()
        if not user_id:
            raise ValueError("user_id is required in RunnableConfig['configurable']")

        message = str(state.get("message") or "").strip()
        namespace = ("assistant", user_id)

        memories: list[str] = []
        try:
            items = await active_store.asearch(namespace, query=message, limit=3)
            memories = [str(item.value.get("text", "")) for item in items if isinstance(item.value, dict)]
        except Exception:
            memories = []

        decision = classify_intent(
            llm,
            message,
            memories,
            active_bot=str(state.get("active_bot") or ""),
        )

        # PATCH-POINT SA3-b (clarify branch): Low confidence or "clarify" routes to `clarify` instead of guessing.
        if decision.bot_id == "clarify" or decision.confidence < CONFIDENCE_THRESHOLD:
            return Command(
                goto="clarify",
                update={
                    "confidence": decision.confidence,
                    "reason": decision.reason,
                    "memories": memories,
                },
            )

        target_node = BOT_TO_NODE.get(decision.bot_id, "clarify")
        if target_node == "clarify":
            return Command(
                goto="clarify",
                update={"confidence": decision.confidence, "reason": decision.reason, "memories": memories},
            )

        try:
            await active_store.aput(
                namespace,
                str(uuid.uuid4()),
                {"text": f"Routed '{message[:120]}' -> {decision.bot_id}"},
            )
        except Exception:
            pass

        return Command(
            goto=target_node,
            update={
                "active_bot": decision.bot_id,
                "confidence": decision.confidence,
                "reason": decision.reason,
                "memories": memories,
            },
        )

    def clarify(state: AssistantState) -> dict[str, Any]:
        return {
            "reply": (
                "Could you clarify what you'd like help with? I can route you to:\n"
                "- **Trip Buddy**: travel plans, weather, stays & bookings\n"
                "- **NPS Analyst**: survey NPS, detractors & revenue at risk\n"
                "- **Doc RAG**: store policy Q&A with citations\n"
                "- **Agentic RAG**: adaptive retrieve-grade-rewrite policy search\n"
                "- **Investment Committee**: company BUY/PASS analysis with risk & HITL approval\n"
                "- **ClaimSense**: insurance claim coverage, PII redaction, fraud & payable decision"
            )
        }

    builder = StateGraph(AssistantState)
    builder.add_node("supervise", supervise)
    builder.add_node("clarify", clarify)
    for node_name, subgraph in mounted.items():
        builder.add_node(node_name, subgraph)
        builder.add_edge(node_name, END)

    builder.add_edge(START, "supervise")
    builder.add_edge("clarify", END)

    return builder.compile(checkpointer=active_cp, store=active_store)
