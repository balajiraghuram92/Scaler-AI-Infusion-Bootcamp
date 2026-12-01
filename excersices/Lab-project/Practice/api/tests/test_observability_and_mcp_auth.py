import asyncio
import os

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, LLMResult
import pytest

from core.observability import RequestIdMiddleware, UsageCallback, request_id_var


def test_usage_callback_computes_cost_when_prices_set(monkeypatch: pytest.MonkeyPatch) -> None:
    """R6: UsageCallback aggregates usage_metadata tokens and computes cost_inr only when both rates exist."""
    monkeypatch.delenv("LLM_INR_PER_1K_INPUT", raising=False)
    monkeypatch.delenv("LLM_INR_PER_1K_OUTPUT", raising=False)

    cb = UsageCallback()
    result = LLMResult(
        generations=[
            [
                ChatGeneration(
                    message=AIMessage(
                        content="hello",
                        usage_metadata={"input_tokens": 1000, "output_tokens": 500, "total_tokens": 1500},
                    )
                )
            ]
        ]
    )
    asyncio.run(cb.on_llm_end(result))
    asyncio.run(cb.on_tool_end("[]", name="search_stays"))

    summary_no_price = cb.summary()
    assert summary_no_price["llm_calls"] == 1
    assert summary_no_price["input_tokens"] == 1000
    assert summary_no_price["output_tokens"] == 500
    assert summary_no_price["cost_inr"] is None
    assert summary_no_price["tool_calls"] == {"search_stays": 1}

    monkeypatch.setenv("LLM_INR_PER_1K_INPUT", "0.10")
    monkeypatch.setenv("LLM_INR_PER_1K_OUTPUT", "0.40")
    summary_priced = cb.summary()
    assert summary_priced["cost_inr"] == pytest.approx(0.30)


def test_request_id_middleware_propagates_to_streaming_generator() -> None:
    """R6: Pure ASGI RequestIdMiddleware echoes valid IDs, replaces bad ones, and keeps ContextVar in streams."""
    app = FastAPI()
    app.add_middleware(RequestIdMiddleware)

    @app.get("/stream")
    async def stream() -> StreamingResponse:
        async def gen():
            yield f"req={request_id_var.get()}\n"

        return StreamingResponse(gen(), media_type="text/plain")

    client = TestClient(app)

    res_valid = client.get("/stream", headers={"X-Request-Id": "req-abc12345"})
    assert res_valid.status_code == 200
    assert res_valid.headers["X-Request-Id"] == "req-abc12345"
    assert res_valid.text.strip() == "req=req-abc12345"

    res_bad = client.get("/stream", headers={"X-Request-Id": "bad id!"})
    assert res_bad.status_code == 200
    gen_id = res_bad.headers["X-Request-Id"]
    assert gen_id != "bad id!"
    assert len(gen_id) == 12
    assert res_bad.text.strip() == f"req={gen_id}"


def test_mcp_bearer_auth_middleware() -> None:
    """R7: MCP HTTP BearerAuthMiddleware rejects missing/wrong tokens (401), allows valid key and /healthz."""
    from mcp_tools.server import BearerAuthMiddleware

    async def dummy_asgi(scope, receive, send) -> None:
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"content-type", b"text/plain")],
            }
        )
        await send({"type": "http.response.body", "body": b"ok"})

    protected = BearerAuthMiddleware(dummy_asgi, expected_key="super-secret-mcp")
    client = TestClient(protected)

    assert client.get("/healthz").status_code == 200
    assert client.post("/mcp").status_code == 401
    assert client.post("/mcp", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.post("/mcp", headers={"Authorization": "Bearer super-secret-mcp"}).status_code == 200
