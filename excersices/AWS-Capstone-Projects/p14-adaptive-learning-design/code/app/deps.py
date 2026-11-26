"""Request identity. The learner id comes from X-User-Id; the reviewer id from X-Reviewer-Id (allow-listed)."""

import asyncio
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, Request

from app.container import Container
from app.progress import learner_level


@dataclass(frozen=True)
class CurrentLearner:
    learner_id: str
    level: str


def get_container(request: Request) -> Container:
    return request.app.state.container


async def get_current_learner(
    x_user_id: str = Header(...),
    container: Container = Depends(get_container),
) -> CurrentLearner:
    learner_id = x_user_id.strip()
    if not learner_id or len(learner_id) > 64:
        raise HTTPException(status_code=401, detail="invalid X-User-Id")
    level = await asyncio.to_thread(learner_level, container.session_factory, learner_id)
    if level is None:
        raise HTTPException(status_code=401, detail="unknown learner")
    return CurrentLearner(learner_id=learner_id, level=level)


async def get_reviewer(
    x_reviewer_id: str = Header(...),
    container: Container = Depends(get_container),
) -> str:
    reviewer = x_reviewer_id.strip()
    if reviewer not in container.settings.reviewer_ids:
        raise HTTPException(status_code=403, detail="not a reviewer")
    return reviewer
