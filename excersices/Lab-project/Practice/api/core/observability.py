from contextvars import ContextVar
import logging
import os
import re
import sys
from typing import Any
import uuid

from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.outputs import LLMResult

logger = logging.getLogger(__name__)

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9-]{8,64}$")
_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s [req=%(request_id)s] %(message)s"


class _RequestIdFilter(logging.Filter):
    """Inject the current async request_id ContextVar into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = request_id_var.get()
        return True


def configure_logging(stream: Any = None) -> None:
    """Configure root logging with request_id injection (idempotent; supports stderr for MCP stdio)."""
    target_stream = stream if stream is not None else sys.stderr
    root = logging.getLogger()
    level_name = (os.getenv("LOG_LEVEL") or "INFO").strip().upper()
    level = getattr(logging, level_name, logging.INFO)
    root.setLevel(level)

    if not root.handlers:
        handler = logging.StreamHandler(target_stream)
        handler.setFormatter(logging.Formatter(_LOG_FORMAT))
        root.addHandler(handler)

    req_filter = _RequestIdFilter()
    for handler in root.handlers:
        if not any(isinstance(f, _RequestIdFilter) for f in handler.filters):
            handler.addFilter(req_filter)


def configure_tracing(service_name: str, app: Any | None = None) -> bool:
    """Configure Azure Monitor OpenTelemetry when APPLICATIONINSIGHTS_CONNECTION_STRING is set."""
    conn_str = (os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING") or "").strip()
    if not conn_str:
        logger.info(
            "OpenTelemetry tracing disabled for %s (APPLICATIONINSIGHTS_CONNECTION_STRING unset)",
            service_name,
        )
        return False

    try:
        from azure.monitor.opentelemetry import configure_azure_monitor
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    except ImportError as exc:
        logger.warning(
            "Azure Monitor OpenTelemetry packages not installed for %s (%s); tracing disabled",
            service_name,
            exc,
        )
        return False

    os.environ.setdefault("OTEL_SERVICE_NAME", service_name)
    configure_azure_monitor(connection_string=conn_str)
    if app is not None:
        FastAPIInstrumentor.instrument_app(app)
    logger.info("Azure Monitor OpenTelemetry enabled for %s", service_name)
    return True


class RequestIdMiddleware:
    """Pure ASGI middleware that propagates X-Request-Id across StreamingResponse generators."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        incoming = ""
        for key, value in scope.get("headers") or ():
            if key.lower() == b"x-request-id":
                incoming = value.decode("latin-1").strip()
                break

        req_id = incoming if _REQUEST_ID_RE.fullmatch(incoming) else uuid.uuid4().hex[:12]
        token = request_id_var.set(req_id)

        async def send_wrapper(message: dict[str, Any]) -> None:
            if message.get("type") == "http.response.start":
                headers = [
                    (k, v)
                    for k, v in (message.get("headers") or [])
                    if k.lower() != b"x-request-id"
                ]
                headers.append((b"x-request-id", req_id.encode("ascii")))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            request_id_var.reset(token)


class UsageCallback(AsyncCallbackHandler):
    """Per-request callback aggregating LLM token counts, tool calls, and optional INR cost."""

    def __init__(self) -> None:
        self.llm_calls = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.tool_calls: dict[str, int] = {}

    async def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        self.llm_calls += 1
        for gen_list in response.generations:
            for gen in gen_list:
                msg = getattr(gen, "message", None)
                meta = getattr(msg, "usage_metadata", None) if msg is not None else None
                if isinstance(meta, dict):
                    self.input_tokens += int(meta.get("input_tokens") or 0)
                    self.output_tokens += int(meta.get("output_tokens") or 0)

    async def on_tool_end(self, output: Any, **kwargs: Any) -> None:
        tool_name = str(kwargs.get("name") or "unknown")
        self.tool_calls[tool_name] = self.tool_calls.get(tool_name, 0) + 1

    def summary(self) -> dict[str, Any]:
        in_rate_raw = (os.getenv("LLM_INR_PER_1K_INPUT") or "").strip()
        out_rate_raw = (os.getenv("LLM_INR_PER_1K_OUTPUT") or "").strip()
        cost_inr: float | None = None
        if in_rate_raw and out_rate_raw:
            try:
                in_rate = float(in_rate_raw)
                out_rate = float(out_rate_raw)
                cost_inr = round(
                    (self.input_tokens / 1000.0) * in_rate
                    + (self.output_tokens / 1000.0) * out_rate,
                    6,
                )
            except ValueError:
                cost_inr = None

        return {
            "llm_calls": self.llm_calls,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cost_inr": cost_inr,
            "tool_calls": dict(self.tool_calls),
        }
