from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from symph.auth.deps import CurrentUser, get_current_user
from symph.database.session import db_manager
from symph.schemas.storage import StorageInfoResponse, StorageTierResponse
from symph.services.storage_service import StorageAdminService

router = APIRouter(prefix="/api/v1/storage", tags=["storage"])


@router.get("")
async def get_storage_info(
    _user: CurrentUser = Depends(get_current_user),
) -> StorageInfoResponse:
    async with db_manager.session_factory() as session:
        svc = StorageAdminService(session)
        total_size = await svc.get_total_size()
        total_items = await svc.get_item_count()
        total_libraries = await svc.get_library_count()
        tier_data = await svc.get_tier_distribution()

    tiers = [
        StorageTierResponse(
            id=t["tier"],
            label=_tier_label(t["tier"]),
            priority=_tier_priority(t["tier"]),
            total_used=t["total_size"],
            file_count=t["count"],
        )
        for t in tier_data
    ]

    return StorageInfoResponse(
        total_size=total_size,
        total_items=total_items,
        total_libraries=total_libraries,
        tiers=tiers,
    )


@router.get("/tiers")
async def list_tiers(
    _user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    return {
        "tiers": [
            {"id": "ram", "label": "RAM Cache", "priority": 0, "is_cache": True},
            {"id": "ssd", "label": "Local SSD", "priority": 1},
            {"id": "hdd", "label": "Local HDD", "priority": 2},
            {"id": "nas", "label": "Network NAS", "priority": 3, "requires_network": True},
            {"id": "s3", "label": "Object Storage", "priority": 4, "requires_network": True},
            {"id": "cold", "label": "Cold Archive", "priority": 5, "requires_network": True},
        ],
    }


def _tier_label(tier_id: str) -> str:
    labels = {
        "ram": "RAM Cache",
        "ssd": "Local SSD",
        "hdd": "Local HDD",
        "nas": "Network NAS",
        "s3": "Object Storage",
        "cold": "Cold Archive",
    }
    return labels.get(tier_id, tier_id)


def _tier_priority(tier_id: str) -> int:
    priorities = {
        "ram": 0,
        "ssd": 1,
        "hdd": 2,
        "nas": 3,
        "s3": 4,
        "cold": 5,
    }
    return priorities.get(tier_id, 99)
