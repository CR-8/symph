from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends

from symph.auth.deps import CurrentUser, get_current_user
from symph.schemas.rating import RatingResponse, RatingSet
from symph.services.rating_service import RatingService
from symph.database.session import db_manager

router = APIRouter(prefix="/api/v1/ratings", tags=["ratings"])


@router.put("")
async def set_rating(
    body: RatingSet,
    current: CurrentUser = Depends(get_current_user),
) -> RatingResponse:
    async with db_manager.session_factory() as session:
        svc = RatingService(session)
        rating = await svc.set_rating(
            user_id=current.id, item_id=body.item_id, rating=body.rating,
        )
        return RatingResponse.model_validate(rating)


@router.get("/{item_id}")
async def get_rating(
    item_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    async with db_manager.session_factory() as session:
        svc = RatingService(session)
        rating = await svc.get_rating(user_id=current.id, item_id=item_id)
        avg = await svc.get_item_average(item_id)
        return {
            "item_id": str(item_id),
            "user_rating": rating.rating if rating else None,
            "average_rating": round(avg, 2) if avg else None,
        }
