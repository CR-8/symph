from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.session import db_manager
from symph.schemas.album import AlbumCreate, AlbumResponse, AlbumUpdate
from symph.schemas.common import paginate
from symph.schemas.items import MediaItemResponse
from symph.services.album_service import AlbumService
from symph.services.item_service import ItemService

router = APIRouter(prefix="/api/v1/albums", tags=["albums"])


async def get_album_service(session: AsyncSession = Depends(db_manager.session)) -> AlbumService:
    return AlbumService(session)


@router.get("")
async def list_albums(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    sort_by: str = Query(default="name", max_length=64),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    artist_id: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=255),
    service: AlbumService = Depends(get_album_service),
) -> dict[str, Any]:
    skip = (page - 1) * page_size
    items, total = await service.list_albums(
        skip=skip, limit=page_size,
        sort_by=sort_by, sort_order=sort_order,
        artist_id=artist_id, search=search,
    )
    return paginate(
        [AlbumResponse.model_validate(a) for a in items],
        total, page, page_size,
    ).model_dump()


@router.get("/{album_id}")
async def get_album(
    album_id: uuid.UUID,
    service: AlbumService = Depends(get_album_service),
) -> AlbumResponse:
    album = await service.get(album_id)
    return AlbumResponse.model_validate(album)


@router.post("", status_code=201)
async def create_album(
    body: AlbumCreate,
    service: AlbumService = Depends(get_album_service),
) -> AlbumResponse:
    album = await service.create(**body.model_dump())
    return AlbumResponse.model_validate(album)


@router.put("/{album_id}")
async def update_album(
    album_id: uuid.UUID,
    body: AlbumUpdate,
    service: AlbumService = Depends(get_album_service),
) -> AlbumResponse:
    album = await service.update(album_id, **body.model_dump(exclude_none=True))
    return AlbumResponse.model_validate(album)


@router.delete("/{album_id}", status_code=204)
async def delete_album(
    album_id: uuid.UUID,
    service: AlbumService = Depends(get_album_service),
) -> None:
    await service.delete(album_id)


@router.get("/{album_id}/tracks")
async def get_album_tracks(
    album_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(db_manager.session),
) -> dict[str, Any]:
    svc = ItemService(session)
    skip = (page - 1) * page_size
    items, total = await svc.list_items(skip=skip, limit=page_size, album_id=album_id)
    return paginate(
        [MediaItemResponse.model_validate(i) for i in items],
        total, page, page_size,
    ).model_dump()
