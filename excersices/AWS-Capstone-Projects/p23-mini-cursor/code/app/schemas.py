"""Action protocol: one JSON object per model reply, validated by Pydantic before any tool runs."""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from app.errors import ActionError


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ListFilesArgs(_Strict):
    path: str = "."


class ReadFileArgs(_Strict):
    path: str


class WriteFileArgs(_Strict):
    path: str
    content: str  # the full new file text; write_file builds the diff itself


class RunTestsArgs(_Strict):
    """No fields on purpose: the model cannot pass a command, a path or a flag."""


class FinishArgs(_Strict):
    summary: str
    tests_passed: bool  # the model's claim; the loop checks it against the last run_tests


class ListFilesCall(_Strict):
    tool: Literal["list_files"]
    args: ListFilesArgs


class ReadFileCall(_Strict):
    tool: Literal["read_file"]
    args: ReadFileArgs


class WriteFileCall(_Strict):
    tool: Literal["write_file"]
    args: WriteFileArgs


class RunTestsCall(_Strict):
    tool: Literal["run_tests"]
    args: RunTestsArgs = Field(default_factory=RunTestsArgs)


class FinishCall(_Strict):
    tool: Literal["finish"]
    args: FinishArgs


AgentAction = Annotated[
    Union[ListFilesCall, ReadFileCall, WriteFileCall, RunTestsCall, FinishCall],
    Field(discriminator="tool"),
]
_ADAPTER: TypeAdapter = TypeAdapter(AgentAction)


def _strip_fence(text: str) -> str:
    """Remove one ```json ... ``` fence if the model added one."""
    if not text.startswith("```"):
        return text
    body = text.split("\n", 1)[1] if "\n" in text else ""
    return body.rsplit("```", 1)[0].strip()


def parse_action(reply: str) -> AgentAction:
    """Return the validated action, or raise ActionError with a short message for the model."""
    try:
        return _ADAPTER.validate_json(_strip_fence(reply.strip()))
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(part) for part in first["loc"]) or "reply"
        raise ActionError(f"invalid action at {where}: {first['msg']}") from exc
