from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.session import db_manager
from symph.schemas.artist import ArtistCreate, ArtistResponse, ArtistUpdate
from symph.schemas.common import paginate
from symph.schemas.items import MediaItemResponse
from symph.services.artist_service import ArtistService
from symph.services.item_service import ItemService

router = APIRouter(prefix="/api/v1/artists", tags=["artists"])


async def get_artist_service(session: AsyncSession = Depends(db_manager.session)) -> ArtistService:
    return ArtistService(session)


@router.get("")
async def list_artists(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    sort_by: str = Query(default="name", max_length=64),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    search: str | None = Query(default=None, max_length=255),
    service: ArtistService = Depends(get_artist_service),
) -> dict[str, Any]:
    skip = (page - 1) * page_size
    items, total = await service.list_artists(
        skip=skip, limit=page_size,
        sort_by=sort_by, sort_order=sort_order,
        search=search,
    )
    return paginate(
        [ArtistResponse.model_validate(a) for a in items],
        total, page, page_size,
    ).model_dump()


@router.get("/{artist_id}")
async def get_artist(
    artist_id: uuid.UUID,
    service: ArtistService = Depends(get_artist_service),
) -> ArtistResponse:
    artist = await service.get(artist_id)
    return ArtistResponse.model_validate(artist)


@router.post("", status_code=201)
async def create_artist(
    body: ArtistCreate,
    service: ArtistService = Depends(get_artist_service),
) -> ArtistResponse:
    artist = await service.create(**body.model_dump())
    return ArtistResponse.model_validate(artist)


@router.put("/{artist_id}")
async def update_artist(
    artist_id: uuid.UUID,
    body: ArtistUpdate,
    service: ArtistService = Depends(get_artist_service),
) -> ArtistResponse:
    artist = await service.update(artist_id, **body.model_dump(exclude_none=True))
    return ArtistResponse.model_validate(artist)


@router.delete("/{artist_id}", status_code=204)
async def delete_artist(
    artist_id: uuid.UUID,
    service: ArtistService = Depends(get_artist_service),
) -> None:
    await service.delete(artist_id)


@router.get("/{artist_id}/tracks")
async def get_artist_tracks(
    artist_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(db_manager.session),
) -> dict[str, Any]:
    svc = ItemService(session)
    skip = (page - 1) * page_size
    items, total = await svc.list_items(skip=skip, limit=page_size, artist_id=artist_id)
    return paginate(
        [MediaItemResponse.model_validate(i) for i in items],
        total, page, page_size,
    ).model_dump()
