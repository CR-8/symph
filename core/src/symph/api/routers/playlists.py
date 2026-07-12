from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query

from symph.auth.deps import CurrentUser, get_current_user, get_optional_user
from symph.database.session import db_manager
from symph.schemas.common import paginate
from symph.schemas.playlist import (
    PlaylistCreate,
    PlaylistItemAdd,
    PlaylistItemResponse,
    PlaylistReorder,
    PlaylistResponse,
    PlaylistUpdate,
)
from symph.services.playlist_service import PlaylistService

router = APIRouter(prefix="/api/v1/playlists", tags=["playlists"])


@router.get("")
async def list_playlists(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current: CurrentUser = Depends(get_optional_user),
) -> dict[str, Any]:
    skip = (page - 1) * page_size
    async with db_manager.session_factory() as session:
        svc = PlaylistService(session)
        items, total = await svc.list_playlists(
            skip=skip, limit=page_size, owner_id=current.id,
        )
        return paginate(
            [PlaylistResponse.model_validate(p) for p in items],
            total, page, page_size,
        ).model_dump()


@router.post("", status_code=201)
async def create_playlist(
    body: PlaylistCreate,
    current: CurrentUser = Depends(get_current_user),
) -> PlaylistResponse:
    async with db_manager.session_factory() as session:
        svc = PlaylistService(session)
        data = body.model_dump()
        if current.id:
            data["owner_id"] = current.id
        pl = await svc.create(**data)
        return PlaylistResponse.model_validate(pl)


@router.get("/{playlist_id}")
async def get_playlist(
    playlist_id: uuid.UUID,
    current: CurrentUser = Depends(get_optional_user),
) -> PlaylistResponse:
    async with db_manager.session_factory() as session:
        svc = PlaylistService(session)
        pl = await svc.get(playlist_id)
        return PlaylistResponse.model_validate(pl)


@router.put("/{playlist_id}")
async def update_playlist(
    playlist_id: uuid.UUID,
    body: PlaylistUpdate,
    current: CurrentUser = Depends(get_current_user),
) -> PlaylistResponse:
    async with db_manager.session_factory() as session:
        svc = PlaylistService(session)
        pl = await svc.update(playlist_id, **body.model_dump(exclude_none=True))
        return PlaylistResponse.model_validate(pl)


@router.delete("/{playlist_id}", status_code=204)
async def delete_playlist(
    playlist_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
) -> None:
    async with db_manager.session_factory() as session:
        svc = PlaylistService(session)
        await svc.delete(playlist_id)


@router.get("/{playlist_id}/items")
async def get_playlist_items(
    playlist_id: uuid.UUID,
    current: CurrentUser = Depends(get_optional_user),
) -> list[PlaylistItemResponse]:
    async with db_manager.session_factory() as session:
        svc = PlaylistService(session)
        items = await svc.get_items(playlist_id)
        return [PlaylistItemResponse.model_validate(i) for i in items]


@router.post("/{playlist_id}/items", status_code=201)
async def add_playlist_item(
    playlist_id: uuid.UUID,
    body: PlaylistItemAdd,
    current: CurrentUser = Depends(get_current_user),
) -> PlaylistItemResponse:
    async with db_manager.session_factory() as session:
        svc = PlaylistService(session)
        item = await svc.add_item(playlist_id, body.item_id, body.position)
        return PlaylistItemResponse.model_validate(item)


@router.delete("/{playlist_id}/items/{item_id}", status_code=204)
async def remove_playlist_item(
    playlist_id: uuid.UUID,
    item_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
) -> None:
    async with db_manager.session_factory() as session:
        svc = PlaylistService(session)
        await svc.remove_item(playlist_id, item_id)


@router.put("/{playlist_id}/items/reorder")
async def reorder_playlist_items(
    playlist_id: uuid.UUID,
    body: PlaylistReorder,
    current: CurrentUser = Depends(get_current_user),
) -> list[PlaylistItemResponse]:
    async with db_manager.session_factory() as session:
        svc = PlaylistService(session)
        items = await svc.reorder_items(playlist_id, body.item_ids)
        return [PlaylistItemResponse.model_validate(i) for i in items]
