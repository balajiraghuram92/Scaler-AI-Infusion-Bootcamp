"""Action protocol: a reply is one JSON action, or a JSON list of up to 4 actions. Pydantic checks it before any tool runs."""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from app.errors import ActionError

MAX_ACTIONS_PER_REPLY = 4


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ListFilesArgs(_Strict):
    path: str = "."


class ReadFileArgs(_Strict):
    path: str


class FindFilesArgs(_Strict):
    pattern: str  # a glob relative to the workspace, e.g. "**/*.py"


class WriteFileArgs(_Strict):
    path: str
    content: str  # the full new file text; write_file builds the diff itself


class RunCommandArgs(_Strict):
    """One command string. The guards split it and check it. It never reaches a shell."""

    command: str


class WebSearchArgs(_Strict):
    query: str  # a short search question, e.g. "latest pytest release"


class FinishArgs(_Strict):
    summary: str
    tests_passed: bool  # the model's claim; the loop checks it against the last pytest run


class ListFilesCall(_Strict):
    tool: Literal["list_files"]
    args: ListFilesArgs


class ReadFileCall(_Strict):
    tool: Literal["read_file"]
    args: ReadFileArgs


class FindFilesCall(_Strict):
    tool: Literal["find_files"]
    args: FindFilesArgs


class WriteFileCall(_Strict):
    tool: Literal["write_file"]
    args: WriteFileArgs


class RunCommandCall(_Strict):
    tool: Literal["run_command"]
    args: RunCommandArgs


class WebSearchCall(_Strict):
    tool: Literal["web_search"]
    args: WebSearchArgs


class FinishCall(_Strict):
    tool: Literal["finish"]
    args: FinishArgs


AgentAction = Annotated[
    Union[ListFilesCall, ReadFileCall, FindFilesCall, WriteFileCall, RunCommandCall, WebSearchCall, FinishCall],
    Field(discriminator="tool"),
]
_ONE: TypeAdapter = TypeAdapter(AgentAction)
_MANY: TypeAdapter = TypeAdapter(list[AgentAction])


def _strip_fence(text: str) -> str:
    """Remove one ```json ... ``` fence if the model added one."""
    if not text.startswith("```"):
        return text
    body = text.split("\n", 1)[1] if "\n" in text else ""
    return body.rsplit("```", 1)[0].strip()


def _first_error(exc: ValidationError) -> ActionError:
    first = exc.errors()[0]
    where = ".".join(str(part) for part in first["loc"]) or "reply"
    return ActionError(f"invalid action at {where}: {first['msg']}")


def parse_actions(reply: str) -> list[AgentAction]:
    """Return the validated actions in one reply, or raise ActionError with a short message for the model."""
    text = _strip_fence(reply.strip())
    try:
        actions = _MANY.validate_json(text) if text.startswith("[") else [_ONE.validate_json(text)]
    except ValidationError as exc:
        raise _first_error(exc) from exc
    if not 1 <= len(actions) <= MAX_ACTIONS_PER_REPLY:
        raise ActionError(f"send 1 to {MAX_ACTIONS_PER_REPLY} actions per reply, got {len(actions)}")
    if len(actions) > 1 and any(isinstance(action, FinishCall) for action in actions):
        raise ActionError("finish must be the only action in its reply")
    return actions
