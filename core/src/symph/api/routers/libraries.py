from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.session import db_manager
from symph.schemas.common import paginate
from symph.schemas.library import (
    LibraryCreate,
    LibraryResponse,
    LibraryUpdate,
)
from symph.services.library_service import LibraryService

router = APIRouter(prefix="/api/v1/libraries", tags=["libraries"])


async def get_library_service(session: AsyncSession = Depends(db_manager.session)) -> LibraryService:
    return LibraryService(session)


@router.get("")
async def list_libraries(
    page: int = 1,
    page_size: int = 50,
    service: LibraryService = Depends(get_library_service),
) -> dict[str, Any]:
    skip = (page - 1) * page_size
    items, total = await service.list_libraries(skip=skip, limit=page_size)
    return paginate(
        [LibraryResponse.model_validate(lib) for lib in items],
        total, page, page_size,
    ).model_dump()


@router.post("", status_code=201)
async def create_library(
    body: LibraryCreate,
    service: LibraryService = Depends(get_library_service),
) -> LibraryResponse:
    lib = await service.create_library(name=body.name, path=body.path, type=body.type)
    return LibraryResponse.model_validate(lib)


@router.get("/{library_id}")
async def get_library(
    library_id: uuid.UUID,
    service: LibraryService = Depends(get_library_service),
) -> LibraryResponse:
    lib = await service.get(library_id)
    return LibraryResponse.model_validate(lib)


@router.put("/{library_id}")
async def update_library(
    library_id: uuid.UUID,
    body: LibraryUpdate,
    service: LibraryService = Depends(get_library_service),
) -> LibraryResponse:
    lib = await service.update_library(
        library_id,
        name=body.name,
        path=body.path,
        type=body.type,
        enabled=body.enabled,
    )
    return LibraryResponse.model_validate(lib)


@router.delete("/{library_id}", status_code=204)
async def delete_library(
    library_id: uuid.UUID,
    service: LibraryService = Depends(get_library_service),
) -> None:
    await service.delete_library(library_id)
