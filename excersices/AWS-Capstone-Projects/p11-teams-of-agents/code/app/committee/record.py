"""Decision record: one JSON file per run, written last. Inputs are hashed so two runs can be compared."""

from langchain_core.runnables import RunnableConfig
import json
import re
import uuid
from pathlib import Path
from typing import Any

from app.core.audit import audit_event, canonical_sha256
from app.core.context import actor_from
from app.core.retention import SAFE_OWNER

PROMPT_VERSION = "committee-v1"


def write_record(root: Path, body: dict[str, Any]) -> Path:
    """One folder per requesting user: root/<requested_by>/<decision_id>.json (28 Nov: per-user folders)."""
    owner = str(body["requested_by"])
    if not SAFE_OWNER.fullmatch(owner):
        raise ValueError(f"unsafe user_id {owner!r}")
    folder = root / owner
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{body['decision_id']}.json"
    path.write_text(json.dumps(body, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    return path


def read_record(root: Path, user_id: str, decision_id: str) -> dict[str, Any] | None:
    """Return a decision record only to the user who requested it. Anyone else gets None, the same as a missing id."""
    if not re.fullmatch(r"[0-9a-f]{32}", decision_id) or not SAFE_OWNER.fullmatch(user_id):  # no path tricks
        return None
    path = root / user_id / f"{decision_id}.json"
    if not path.exists():
        return None
    body = json.loads(path.read_text(encoding="utf-8"))
    return body if body.get("requested_by") == user_id else None


def make_record(root: Path, model_name: str):
    def write_record_node(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        actor = actor_from(config)
        decided = "verdict" in state  # the chair is the last step that can produce a verdict
        status = "decided" if decided else "no_decision"
        final = state["verdict"]["final_decision"] if decided else "NO_DECISION"
        inputs = {
            "company_id": state.get("company_id"),
            "position_pct": state.get("position_pct"),
            "company": state.get("company"),
            "prompt_version": PROMPT_VERSION,
        }
        event = audit_event(len(state.get("audit", [])) + 1, "write_record", "node_done",
                            state["case_id"], actor)
        body = {
            "decision_id": uuid.uuid4().hex,
            "case_id": state["case_id"],
            "company_id": state.get("company_id"),
            "position_pct": state.get("position_pct"),
            "status": status,
            "final_decision": final,
            "risk": state.get("risk"),
            "transcript": state.get("transcript", []),
            "verdict": state.get("verdict"),
            "escalation": state.get("escalation"),
            "inputs_sha256": canonical_sha256(inputs),
            "model": model_name,
            "prompt_version": PROMPT_VERSION,
            "requested_by": actor,
            "audit": [*state.get("audit", []), event],
        }
        path = write_record(root, body)
        return {"record": body, "record_path": str(path), "audit": [event]}

    return write_record_node
