"""Read the authenticated user from the graph config. The LLM never supplies it."""

from langchain_core.runnables import RunnableConfig


def user_id_from(config: RunnableConfig) -> str:
    user_id = (config.get("configurable") or {}).get("user_id")
    if not user_id:
        raise RuntimeError("user_id missing from graph config")
    return str(user_id)
