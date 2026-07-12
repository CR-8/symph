from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query

from symph.auth.deps import CurrentUser, get_current_user
from symph.schemas.common import paginate
from symph.schemas.playback import PlaybackRecord, PlaybackResponse
from symph.services.playback_service import PlaybackService
from symph.database.session import db_manager

router = APIRouter(prefix="/api/v1/playback", tags=["playback"])


@router.post("", status_code=201)
async def record_playback(
    body: PlaybackRecord,
    current: CurrentUser = Depends(get_current_user),
) -> PlaybackResponse:
    async with db_manager.session_factory() as session:
        svc = PlaybackService(session)
        pb = await svc.record(
            user_id=current.id,
            item_id=body.item_id,
            position=body.position,
            duration=body.duration,
            completed=body.completed,
        )
        return PlaybackResponse.model_validate(pb)


@router.get("")
async def list_playback_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    item_id: uuid.UUID | None = None,
    current: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    skip = (page - 1) * page_size
    async with db_manager.session_factory() as session:
        svc = PlaybackService(session)
        items, total = await svc.list_history(
            user_id=current.id, skip=skip, limit=page_size, item_id=item_id,
        )
        return paginate(
            [PlaybackResponse.model_validate(p) for p in items],
            total, page, page_size,
        ).model_dump()
