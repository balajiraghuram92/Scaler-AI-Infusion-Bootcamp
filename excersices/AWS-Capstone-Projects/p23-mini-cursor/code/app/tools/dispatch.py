"""Route one validated action to its tool. Refusals and tool errors become observations the model can read."""

from __future__ import annotations

from typing import Union

from app.errors import GuardError, ToolError
from app.schemas import ListFilesCall, ReadFileCall, RunTestsCall, WriteFileCall
from app.state import ToolContext
from app.tools.files import list_files, read_file, write_file
from app.tools.runner import run_tests

ToolCall = Union[ListFilesCall, ReadFileCall, WriteFileCall, RunTestsCall]


def execute(ctx: ToolContext, action: ToolCall) -> str:
    try:
        if isinstance(action, ListFilesCall):
            return list_files(ctx.ws, action.args.path)
        if isinstance(action, ReadFileCall):
            return read_file(ctx, action.args.path)
        if isinstance(action, WriteFileCall):
            return write_file(ctx, action.args.path, action.args.content)
        if isinstance(action, RunTestsCall):
            return run_tests(ctx)
        raise TypeError(f"no tool for {type(action).__name__}")
    except GuardError as exc:
        ctx.log.refusals.append(f"{action.tool}: {exc}")
        return f"refused: {exc}"
    except ToolError as exc:
        return f"error: {exc}"
    except OSError as exc:
        return f"error: {exc.strerror or type(exc).__name__}"
