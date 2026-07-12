from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.models.media_item import MediaType
from symph.database.session import db_manager
from symph.schemas.search import AutocompleteResponse, SearchResponse, SearchResultItem
from symph.services.search_service import SearchService

router = APIRouter(prefix="/api/v1/search", tags=["search"])


async def get_search_service(session: AsyncSession = Depends(db_manager.session)) -> SearchService:
    engine = db_manager._engine
    return SearchService(session, engine)


@router.get("/query")
async def search(
    q: str = Query(min_length=1, max_length=255),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    media_type: MediaType | None = None,
    library_id: uuid.UUID | None = None,
    use_fts: bool = True,
    service: SearchService = Depends(get_search_service),
) -> SearchResponse:
    if use_fts:
        items, total = await service.search_fts(
            query=q, page=page, page_size=page_size,
            media_type=media_type, library_id=library_id,
        )
    else:
        items, total = await service.search(
            query=q, page=page, page_size=page_size,
            media_type=media_type, library_id=library_id,
        )
    total_pages = max(1, (total + page_size - 1) // page_size)
    return SearchResponse(
        items=[SearchResultItem.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/autocomplete")
async def autocomplete(
    q: str = Query(min_length=1, max_length=255),
    limit: int = Query(default=10, ge=1, le=50),
    service: SearchService = Depends(get_search_service),
) -> AutocompleteResponse:
    suggestions = await service.autocomplete(query=q, limit=limit)
    return AutocompleteResponse(suggestions=suggestions)
