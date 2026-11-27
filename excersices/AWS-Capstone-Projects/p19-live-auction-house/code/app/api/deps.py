"""FastAPI dependencies: the authenticated user id and the app container.

v1 trusts the X-User-Id header. It is a stand-in for real auth (DESIGN.md section 8).
The container is typed Any here, so importing this module (and routes.py, which uses it) pulls in no
later phase. The real type is app.container.Container.
"""

from typing import Any

from fastapi import Header, HTTPException, Request


def get_current_user(x_user_id: str | None = Header(default=None)) -> str:
    if x_user_id is None or not x_user_id.strip():
        raise HTTPException(status_code=401, detail="X-User-Id header is required")
    return x_user_id.strip()


def get_container(request: Request) -> Any:
    container: Any = request.app.state.container
    return container
