"""Gradio chat UI. Sends each message to the FastAPI POST /chat endpoint and shows the reply.

Run from code/: python -m app.ui   (needs INVENTORY_API_URL and INVENTORY_API_KEY)
"""

from __future__ import annotations

import os
from collections.abc import Callable

import gradio as gr
import httpx

from app.core.config import load_env, require_env

REQUEST_TIMEOUT_SECONDS = 60.0  # a cold start after scale-to-zero can take a while


def make_ask(api_url: str, api_key: str) -> Callable[[str, list], str]:
    endpoint = f"{api_url.rstrip('/')}/chat"

    def ask(message: str, history: list) -> str:
        try:
            response = httpx.post(
                endpoint,
                json={"message": message},
                headers={"X-API-Key": api_key},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except httpx.HTTPError as exc:
            raise gr.Error("Could not reach the agent API. Check INVENTORY_API_URL.") from exc
        if response.status_code != 200:
            raise gr.Error(f"The agent API returned HTTP {response.status_code}. Check the API logs.")
        return str(response.json()["reply"])

    return ask


def build_ui() -> gr.ChatInterface:
    load_env()
    ask = make_ask(require_env("INVENTORY_API_URL"), require_env("INVENTORY_API_KEY"))
    return gr.ChatInterface(
        fn=ask,
        title="Inventory assistant",
        description="Ask about stock, low stock items, or a reorder draft. The data is fictional.",
    )


if __name__ == "__main__":
    build_ui().launch(server_name="0.0.0.0", server_port=int(os.getenv("PORT", "7860")))
