"""Release manifest: a fingerprint of the model id, the prompts and the gate config. A changed fingerprint means
a changed release, even when no code changed (DESIGN section 12, the version rule). Plain hashing, no I/O."""
import hashlib
import json
from typing import Any


def fingerprint(obj: Any) -> str:
    """Short, stable hash of anything JSON-serialisable. Sorted keys: the same content gives the same hash."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def build_manifest(model_id: str, prompts: dict[str, str], config: dict[str, Any]) -> dict[str, Any]:
    parts = {
        "model": fingerprint(model_id),
        **{f"prompt:{name}": fingerprint(text) for name, text in sorted(prompts.items())},
        "config": fingerprint(config),
    }
    return {"model_id": model_id, "parts": parts, "version": fingerprint(parts)}


def diff_manifests(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Names of the parts that changed, for a release note such as 'prompt:rationale changed'."""
    keys = sorted(set(old["parts"]) | set(new["parts"]))
    return [key for key in keys if old["parts"].get(key) != new["parts"].get(key)]


def pin_warnings(model_id: str) -> list[str]:
    """A moving alias such as '...-latest' can change behaviour with no change on your side."""
    if "latest" in model_id:
        return [f"'{model_id}' looks like a moving alias; pin an exact model version"]
    return []
