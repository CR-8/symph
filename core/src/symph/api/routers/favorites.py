from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query

from symph.auth.deps import CurrentUser, get_current_user
from symph.schemas.common import paginate
from symph.schemas.favorite import FavoriteResponse, FavoriteToggle
from symph.services.favorite_service import FavoriteService
from symph.database.session import db_manager

router = APIRouter(prefix="/api/v1/favorites", tags=["favorites"])


@router.get("")
async def list_favorites(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    skip = (page - 1) * page_size
    async with db_manager.session_factory() as session:
        svc = FavoriteService(session)
        items, total = await svc.list_favorites(
            user_id=current.id, skip=skip, limit=page_size,
        )
        return paginate(
            [FavoriteResponse.model_validate(f) for f in items],
            total, page, page_size,
        ).model_dump()


@router.post("/toggle")
async def toggle_favorite(
    body: FavoriteToggle,
    current: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    async with db_manager.session_factory() as session:
        svc = FavoriteService(session)
        is_fav = await svc.toggle(user_id=current.id, item_id=body.item_id)
        return {"item_id": str(body.item_id), "is_favorited": is_fav}


@router.get("/check/{item_id}")
async def check_favorite(
    item_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    async with db_manager.session_factory() as session:
        svc = FavoriteService(session)
        is_fav = await svc.is_favorited(user_id=current.id, item_id=item_id)
        return {"item_id": str(item_id), "is_favorited": is_fav}
