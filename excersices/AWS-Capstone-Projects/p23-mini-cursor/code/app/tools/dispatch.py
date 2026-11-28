"""Route one validated action to its tool. Refusals and tool errors become observations the model can read."""

from __future__ import annotations

from app.errors import GuardError, ToolError
from app.schemas import AgentAction, FindFilesCall, ListFilesCall, ReadFileCall, RunCommandCall, WebSearchCall, WriteFileCall
from app.state import ToolContext
from app.tools.commands import run_command
from app.tools.files import find_files, list_files, read_file, write_file
from app.tools.search import web_search


def execute(ctx: ToolContext, action: AgentAction) -> str:
    try:
        if isinstance(action, ListFilesCall):
            return list_files(ctx.ws, action.args.path)
        if isinstance(action, ReadFileCall):
            return read_file(ctx, action.args.path)
        if isinstance(action, FindFilesCall):
            return find_files(ctx.ws, action.args.pattern)
        if isinstance(action, WriteFileCall):
            return write_file(ctx, action.args.path, action.args.content)
        if isinstance(action, RunCommandCall):
            return run_command(ctx, action.args.command)
        if isinstance(action, WebSearchCall):
            return web_search(ctx, action.args.query)  # a missing TAVILY_API_KEY raises ValueError: fail fast
        raise TypeError(f"no tool for {type(action).__name__}")
    except GuardError as exc:
        ctx.log.refusals.append(f"{action.tool}: {exc}")
        return f"refused: {exc}"
    except ToolError as exc:
        return f"error: {exc}"
    except OSError as exc:
        return f"error: {exc.strerror or type(exc).__name__}"
