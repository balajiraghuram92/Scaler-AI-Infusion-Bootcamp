import uuid, asyncio
from typing import Any,Literal, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from bots.trip_buddy.rag import  search_travel_tips 
from bots.trip_buddy.store import build_plan_from_db, find_place_in_message, save_booking
from core.users import SessionLocal, User, save_user_prefs
from core.llminfo import enquire_llm

class TripState(TypedDict, total=False):
    message:str
    place_id:str
    cheaper:bool
    feedback:str
    has_prefs:bool
    prefs:dict[str, Any]
    past_memories: list[str]
    tips: list[dict[str, Any]]
    plan:dict[str, Any]
    approved_payload:dict[str, Any]
    decision: str
    reply: str

def _load_db_user_prefs(user_id: uuid.UUID) -> tuple[bool, dict[str, Any]]:
    with SessionLocal() as db:
        user = db.get(User, user_id)
        has_prefs = bool(user and user.has_prefs)
        prefs = dict(user.prefs) if user and user.prefs else {}
        return has_prefs,prefs
 
   
async def load_memory(state:TripState, config:RunnableConfig,*, store: BaseStore) -> dict[str, Any]:
    user_id = _get_user_id(config)
    uid_str = str(user_id)

    pref_item = await store.aget(("prefs", uid_str), "profile")
    if pref_item is not None and isinstance(pref_item.value, dict):
        has_pref = True
        prefs = pref_item.value
    else:
        has_pref,prefs = await asyncio.to_thread(_load_db_user_prefs, user_id)
        if has_pref and prefs:
            await store.aput(("prefs", uid_str), "profile", prefs, index=False)

    msg = state.get("message", "")
    place_id = await asyncio.to_thread(find_place_in_message, msg)

    past_memories: list[str] = []
    if msg.strip():
        mem_items = await store.asearch(("memories", uid_str), query=msg,limit=2)
        past_memories = [
            it.value["text"] for it in mem_items if isinstance(it.value, dict) and "text" in it.value
        ]

    return {
            "has_prefs": has_pref,
            "prefs": prefs,
            "past_memories": past_memories,
            "place_id" : place_id,
            "cheaper" : False
        }

async def onboarding(
        state:TripState,
        config:RunnableConfig,*,
        store: BaseStore,) -> dict[str, Any]:
    if state.get("has_prefs"):
        return {}
    
    resume_val = interrupt(_build_input_interrupt())
    action = resume_val.get("action", "skip")
    values = resume_val.get("values") or{
        "food": "No preference",
        "pace" : "Balanced",
        "avoid" : ""
    }

    prefs = {**values, "source": "user" if action == "submit" else "default"}
    user_id = _get_user_id(config)
    await store.aput(("prefs", str(user_id)), "profile", prefs, index=False)
    await asyncio.to_thread(save_user_prefs, user_id, prefs)
    
    return {
        "has_prefs" : True,
        "prefs" : prefs,
    }

def _get_user_id(config: RunnableConfig) -> uuid.UUID:
    raw = config.get("configurable", {}).get("user_id")
    if not raw:
        raise RuntimeError("user_id is missing from graph config")
    return uuid.UUID(str(raw)) 

def _build_input_interrupt() -> dict[str, Any]:
    return {  "id": f"int-{uuid.uuid4().hex[:8]}",
        "kind": "input",
        "title": "Your travel preferences",
        "prompt": "Only what I couldn't tell from your message. You can skip and I'll use defaults.",
        "fields": [
            {
                "name": "food",
                "label": "Food",
                "type": "select",
                "options": ["No preference", "Vegetarian", "Vegan", "Non-vegetarian"],
            },
            {
                "name": "pace",
                "label": "Pace",
                "type": "select",
                "options": ["Relaxed", "Balanced", "Packed"],
            },
            {
                "name": "avoid",
                "label": "Anything to avoid?",
                "type": "text",
                "placeholder": "e.g. crowded beaches, long drives",
            },
        ],
        "allow_skip": True,
    }

async def planner(state:TripState)->dict[str, Any]:
    place_id = state.get("place_id", "GOA")
    cheaper = state.get("cheaper", False)
    plan = await asyncio.to_thread(build_plan_from_db, place_id=place_id, cheaper=cheaper)
    place_name = plan["place_name"]

    tips = await asyncio.to_thread(
        search_travel_tips,
        query=f"{state.get('message', '')} {place_name}",
        place_id=place_id,
        k= 3,
    ) 

    memories = state.get("past_memories") or []
    user_prefs = state.get('prefs', {})
    trip_block = "\n".join(f"-[{t['doc_id']}] {t['content']}" for t in tips) 
    prompt = ( 
        f"You are a Trip Buddy Planner. Write a concise 3-4 sentence recommendation for {place_name}.\n"
        f"user request: {state.get('message', '')}\n"
        f"Past trip memories: {memories}\n"
        f"User preferences: {user_prefs}\n"
        f"Selected stay from DB: {plan['stay_name']} at ₹{plan['room_price']}/night\n"
        f"best months:{plan['best_months']}, cheaper_replan={cheaper},feedback={state.get('feedback', '')}. \n"
        f"RRF Retrieved travel tips(MUST cite the [doc_id] tags inline):\n{trip_block}"
    )

    reply =  await asyncio.to_thread(enquire_llm, prompt=prompt)

    return {
        "plan" : plan,
        "tips" : tips,
        "reply" : reply,
    }


async def approval(state:TripState) -> dict[str, Any]:
    plan = state["plan"]
    resume_val = interrupt(plan["interrupt"])
    action = resume_val.get("action")

    if action == 'approve':
        return {
            "decision" : "approve",
            "approved_payload" :plan["interrupt"]["payload"],
        }
    return {
        "decision" : "reject",
        "cheaper" : True,
        "feedback" : resume_val.get("feedback") or "something cheaper"
    }

async def book_trip(state: TripState, config:RunnableConfig, *, store: BaseStore) -> dict[str, Any]:
    user_id = _get_user_id(config)
    payload = state["approved_payload"]
    code = await asyncio.to_thread(save_booking, user_id=user_id, payload=payload)

    memory_text = (
        f"Booked {payload['stay_name']} in {payload['place_id']} for "
        f"{payload['nights']} nights at  ₹{payload['total_per_person']:,}/person"
    )

    await store.aput(
        ("memories", str(user_id)),
        str(uuid.uuid4()),
        {"text": memory_text},
        )
    
    return {
        "reply":(
            f"Booked in PostgreSQL! Confirmation {code} for {payload['stay_name']} "
            f"({payload['nights']} nights, ₹{payload['total_per_person']:,}/person). "
            f"Saved to your personal episodic memory in pgvector!"
        )
    }

def route_after_approval(state:TripState) -> Literal["planner", "book_trip"]:
    if state.get("decision") == "approve":
        return "book_trip"
    return "planner"

def build_trip_graph(
        checkpointer: BaseCheckpointSaver | None = None,
        store: BaseStore | None = None,
):
    builder = StateGraph(TripState)
    builder.add_node("load_memory", load_memory)
    builder.add_node("onboarding", onboarding)
    builder.add_node("planner", planner)
    builder.add_node("approval", approval)
    builder.add_node("book_trip", book_trip)

    builder.add_edge(START, "load_memory")
    builder.add_edge("load_memory", "onboarding")
    builder.add_edge("onboarding", "planner")
    builder.add_edge("planner", "approval")
    builder.add_conditional_edges("approval", route_after_approval)
    builder.add_edge("book_trip", END)

    return builder.compile(
        checkpointer=checkpointer or InMemorySaver(),
        store = store or InMemoryStore(),
        )

trip_graph = build_trip_graph()