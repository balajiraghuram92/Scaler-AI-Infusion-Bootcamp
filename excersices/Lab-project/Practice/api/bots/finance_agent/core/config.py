"""Environment access. Reads variable names only; values are never printed."""

import os

from dotenv import load_dotenv

load_dotenv()  # loads .env from the project folder if present


def env(name: str) -> str:
    """Return a stripped environment value, or an empty string when it is unset."""
    return (os.getenv(name) or "").strip()
