"""user_id comes from the caller's config, never from model output."""

from langchain_core.runnables import RunnableConfig


def user_id_from_config(config: RunnableConfig) -> str:
    """Read config["configurable"]["user_id"]; raise if it is missing or blank."""
    configurable = config.get("configurable") or {}
    user_id = str(configurable.get("user_id") or "").strip()
    if not user_id:
        raise ValueError("user_id is missing from config['configurable']; the caller must set it")
    return user_id
