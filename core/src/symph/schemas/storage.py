from __future__ import annotations

from pydantic import BaseModel


class StorageTierResponse(BaseModel):
    id: str
    label: str
    priority: int
    max_size: int | None = None
    cost_per_gb: float = 0.0
    is_cache: bool = False
    requires_network: bool = False
    total_used: int = 0
    total_capacity: int | None = None
    file_count: int = 0


class StorageInfoResponse(BaseModel):
    total_size: int
    total_items: int
    total_libraries: int
    tiers: list[StorageTierResponse]


class StorageMigrationRequest(BaseModel):
    item_id: str
    target_tier: str


class StorageMigrationResponse(BaseModel):
    item_id: str
    source_tier: str
    target_tier: str
    status: str
    reason: str | None = None
