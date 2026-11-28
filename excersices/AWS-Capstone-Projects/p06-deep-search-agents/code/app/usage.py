"""Token counts from a model reply. Providers report usage in usage_metadata. A reply without it counts as zero tokens."""


def total_tokens(reply: object) -> int:
    usage = getattr(reply, "usage_metadata", None) or {}
    try:
        return int(usage.get("total_tokens") or 0)
    except (TypeError, ValueError):
        return 0
