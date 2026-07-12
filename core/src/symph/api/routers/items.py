from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.session import db_manager
from symph.schemas.common import paginate
from symph.schemas.items import MediaItemListParams, MediaItemResponse, TrackResponse
from symph.services.item_service import ItemService

router = APIRouter(prefix="/api/v1/items", tags=["items"])


async def get_item_service(session: AsyncSession = Depends(db_manager.session)) -> ItemService:
    return ItemService(session)


@router.get("")
async def list_items(
    params: MediaItemListParams = Depends(),
    service: ItemService = Depends(get_item_service),
) -> dict[str, Any]:
    skip = (params.page - 1) * params.page_size
    items, total = await service.list_items(
        skip=skip,
        limit=params.page_size,
        media_type=params.media_type,
        library_id=params.library_id,
        artist_id=params.artist_id,
        album_id=params.album_id,
        genre_id=params.genre_id,
        search=params.search,
        sort_by=params.sort_by,
        sort_order=params.sort_order,
    )
    return paginate(
        [MediaItemResponse.model_validate(item) for item in items],
        total, params.page, params.page_size,
    ).model_dump()


@router.get("/{item_id}")
async def get_item(
    item_id: uuid.UUID,
    service: ItemService = Depends(get_item_service),
) -> MediaItemResponse:
    item = await service.get(item_id)
    return MediaItemResponse.model_validate(item)


@router.get("/{item_id}/track")
async def get_track(
    item_id: uuid.UUID,
    service: ItemService = Depends(get_item_service),
) -> TrackResponse:
    track = await service.get_track_with_relations(item_id)
    return TrackResponse.model_validate(track)
