import asyncio, sys
import logging
import os
from pathlib import Path
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore
from psycopg_pool import AsyncConnectionPool


from bots import BOTS
from core.observability import (
    RequestIdMiddleware,
    configure_logging,
    configure_tracing,
)
from core.users import get_db, list_users, DATABASE_URL
from bots.trip_buddy.graph import build_trip_graph, trigger_downstream_warmup
from bots.trip_buddy.rag import EMBED_DIM
from core.llminfo import get_embeddings

configure_logging()
logger = logging.getLogger(__name__)


async def _load_mcp_tools() -> list[Any] | None:
    if os.getenv("USE_MCP", "false").strip().lower() != "true":
        return None

    from langchain_mcp_adapters.client import MultiServerMCPClient

    mcp_url = os.getenv("MCP_SERVER_URL", "").strip()
    if mcp_url:
        headers: dict[str, str] = {}
        mcp_key = os.getenv("MCP_API_KEY", "").strip()
        if mcp_key:
            headers["Authorization"] = f"Bearer {mcp_key}"
        server_cfg: dict[str, Any] = {
            "transport": "streamable_http",
            "url": mcp_url,
            "headers": headers,
        }
    else:
        server_script = str(Path(__file__).resolve().parent / "mcp_tools" / "server.py")
        server_cfg = {
            "transport": "stdio",
            "command": sys.executable,
            "args": [server_script],
        }

    client = MultiServerMCPClient({"trip_buddy": server_cfg})
    tools = await client.get_tools()
    logger.info("Loaded %d tools from Trip Buddy MCP server", len(tools))
    return tools


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    conninfo = DATABASE_URL.replace("postgresql+psycopg://", "postgresql://", 1)
    async with AsyncConnectionPool(
        conninfo=conninfo,
        max_size=10,
        kwargs={"autocommit":True, "prepare_threshold": 0},
    ) as pool:
        checkpointer = AsyncPostgresSaver(pool)
        store = AsyncPostgresStore(
            pool,
            index = {
                "dims" : EMBED_DIM,
                "embed" : get_embeddings(dimensions=EMBED_DIM),
                "fields" : ["text"],
            },
        )
        await checkpointer.setup()
        await store.setup()
        configure_tracing("trip-buddy-api", app=app)
        mcp_tools = await _load_mcp_tools()
        app.state.checkpointer = checkpointer
        app.state.store = store
        app.state.trip_graph = build_trip_graph(checkpointer=checkpointer,store=store,tools=mcp_tools)
        yield

app = FastAPI(title="Help Bots API", lifespan=lifespan)
app.add_middleware(RequestIdMiddleware)

@app.get("/api/health")
def health() -> dict[str,str]:
    return {"status": "ok"}

@app.get("/api/warmup")
async def warmup() -> dict[str, Any]:
    triggered = trigger_downstream_warmup()
    return {"status": "ok", "downstream_warmup_triggered": triggered}

@app.get("/api/users")
async def get_users(db: Session = Depends(get_db)) -> list[dict]:
    trigger_downstream_warmup()
    return await asyncio.to_thread(list_users, db)


for bot_id,bot_router in BOTS:
    app.include_router(bot_router, prefix=f"/api/bots/{bot_id}", tags=[bot_id])


