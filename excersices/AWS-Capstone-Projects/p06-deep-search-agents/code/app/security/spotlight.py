"""Spotlighting: fetched text is wrapped in tags with a random name, so the model can tell page data from its own instructions."""
import secrets


def new_nonce() -> str:
    return secrets.token_hex(4)


def spotlight(text: str, nonce: str) -> str:
    tag = f"page-{nonce}"
    return f"<{tag}>\n{text}\n</{tag}>"
