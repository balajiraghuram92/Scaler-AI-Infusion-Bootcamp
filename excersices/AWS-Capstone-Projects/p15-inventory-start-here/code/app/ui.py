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


def make_lookup(api_url: str, api_key: str) -> Callable[[str], str]:
    """The Lookup SKU button: GET /inventory/{sku}. Shows the numbers, or the HTTP status on failure."""
    base = api_url.rstrip("/")

    def lookup(sku: str) -> str:
        clean = (sku or "").strip().upper()
        if not clean:
            return "Type a SKU first, for example SKU001."
        try:
            response = httpx.get(
                f"{base}/inventory/{clean}", headers={"X-API-Key": api_key}, timeout=REQUEST_TIMEOUT_SECONDS
            )
        except httpx.HTTPError as exc:
            raise gr.Error("Could not reach the agent API. Check INVENTORY_API_URL.") from exc
        if response.status_code != 200:
            return f"Lookup failed: HTTP {response.status_code}."
        data = response.json()
        reorder = "yes" if data["reorder_now"] else "no"
        return (
            f"**{data['sku']}** {data['name']}: {data['on_hand']} on hand, reorder point {data['reorder_point']}, "
            f"reorder now: {reorder}, days to reorder: {data['days_to_reorder'] or 'none due'}."
        )

    return lookup


def build_ui() -> gr.Blocks:
    load_env()
    api_url, api_key = require_env("INVENTORY_API_URL"), require_env("INVENTORY_API_KEY")
    ask, lookup = make_ask(api_url, api_key), make_lookup(api_url, api_key)
    with gr.Blocks(title="Inventory assistant") as demo:
        gr.Markdown("# Inventory assistant\nAsk about stock, low stock items, or a reorder draft. The data is fictional.")
        with gr.Row():
            with gr.Column(scale=1):
                sku_box = gr.Textbox(label="SKU", placeholder="SKU001")
                lookup_button = gr.Button("Lookup SKU")
                numbers = gr.Markdown()
            with gr.Column(scale=2):
                gr.ChatInterface(fn=ask)
        lookup_button.click(lookup, inputs=sku_box, outputs=numbers)
    return demo


if __name__ == "__main__":
    build_ui().launch(server_name="0.0.0.0", server_port=int(os.getenv("PORT", "7860")))
