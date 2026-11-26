"""Who is acting. Read only from the run config (the authenticated request), never from model output."""

from langchain_core.runnables import RunnableConfig


def actor_from(config: RunnableConfig) -> str:
    raw = (config.get("configurable") or {}).get("user_id")
    if not raw:
        raise RuntimeError("user_id missing from run config: the caller must set configurable.user_id")
    return str(raw)
