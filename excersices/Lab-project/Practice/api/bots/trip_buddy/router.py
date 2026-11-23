import asyncio
import re
from collections.abc import AsyncGenerator
from typing import Any


from fastapi import APIRouter,Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langgraph.types import Command
from fastapi import APIRouter,Depends,Request

from bots.trip_buddy.graph import trip_graph
from bots.trip_buddy.rag import ingest_pending_tips
from core.sse import sse
from core.users import User, get_current_user, require_admin


router = APIRouter()

SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "X-Accel-Buffering" : "no",
}


class ChatRequest(BaseModel):
    thread_id:str
    message: str

class ResumeRequest(BaseModel):
    thread_id:str
    interrupt_id:str
    resume: dict[str, Any]

async def _stream_text(text:str) -> AsyncGenerator[str,None]:
    for chunk in re.split(r"(\s+)", text):
        if chunk:
            await asyncio.sleep(0.03)
            yield sse({
                "type" : "token",
                "text" : chunk})

async def _stream_graph(
        graph:Any,
        graph_input:Any,
        thread_id: str,
        user: User,
) -> AsyncGenerator[str, None]:
    config = {
        "configurable":{
            "thread_id": thread_id,
            "user_id" : str(user.user_id),
        }
    }
    try:
        async for chunk in graph.astream(
            graph_input,
            config,
            stream_mode="updates",
        ):
            for node_name, node_output in chunk.items():
                if node_name == "__interrupt__":
                    for intr in node_output:
                        yield sse({
                            "type" : "interrupt",
                            "interrupt" : intr.value})
                    continue

                yield sse(
                    {
                        "type" : "tool",
                        "name" : f"node:{node_name}",
                        "status" : "start",
                        "detail" : f"user={user.display_name}",
                    }
                )
                await asyncio.sleep(0.25)
                yield sse(
                    {
                        "type" : "tool",
                        "name" : f"node:{node_name}",
                        "status" : "end",
                    }
                )

                if isinstance(node_output,dict) and node_output.get("reply"):
                    async for ev in _stream_text(node_output["reply"]):
                        yield ev
        yield sse({"type" : "done"})
    except Exception as e:
        yield sse({
            "type": "error",
            "message" : str(e)})

@router.post("/chat")
async def chat(
    req: ChatRequest,
    request:Request,
    user: User = Depends(get_current_user),
)-> StreamingResponse:     
    graph = getattr(request.app.state, "trip_graph", trip_graph)        
    return StreamingResponse(
       _stream_graph(graph,
        { "message" : req.message},
           req.thread_id, user),
        media_type = "text/event-stream",
        headers=SSE_HEADERS, 
    )


@router.post("/resume")
async def resume(
    req: ResumeRequest,
    request:Request,
    user: User = Depends(get_current_user),
) -> StreamingResponse: 
    graph= getattr(request.app.state, "trip_graph", trip_graph)
    return StreamingResponse(
        _stream_graph(graph, Command(resume=req.resume), req.thread_id, user),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@router.post("/admin/ingest", dependencies=[Depends(require_admin)])
def admin_ingest() -> dict[str, Any]:
    """
    Trigger batch embdedding of unindexed travel_tips (runs in worker threadpool).
    """

    stats = ingest_pending_tips()
    return {"status" : "ok", **stats}