from __future__ import annotations

import logging
from collections.abc import AsyncIterator


from symph.storage.interfaces import IStorageProvider, StorageTier

_logger = logging.getLogger(__name__)


class TierRouter:
    def __init__(self, tiers: dict[str, StorageTier]) -> None:
        self._tiers = tiers
        self._providers: dict[str, IStorageProvider] = {}
        self._primary_tier: str = "ssd"

    def register_provider(self, tier_id: str, provider: IStorageProvider) -> None:
        self._providers[tier_id] = provider

    def set_primary(self, tier_id: str) -> None:
        if tier_id not in self._tiers:
            msg = f"Unknown tier: {tier_id}"
            raise ValueError(msg)
        self._primary_tier = tier_id

    def get_provider(self, tier_id: str) -> IStorageProvider:
        provider = self._providers.get(tier_id)
        if provider is None:
            msg = f"No provider registered for tier: {tier_id}"
            raise ValueError(msg)
        return provider

    def sorted_tiers(self) -> list[tuple[str, StorageTier]]:
        return sorted(self._tiers.items(), key=lambda x: x[1].priority)

    async def get_tier_for_item(self, path: str) -> str | None:
        for tier_id, _ in self.sorted_tiers():
            provider = self._providers.get(tier_id)
            if provider is None:
                continue
            if await provider.exists(path):
                return tier_id
        return None

    async def read_from_best(self, path: str) -> AsyncIterator[bytes]:
        best = await self.get_tier_for_item(path)
        if best is None:
            msg = f"Item not found in any tier: {path}"
            raise FileNotFoundError(msg)
        provider = self._providers[best]
        async for chunk in provider.read(path):
            yield chunk

    async def write_to_primary(self, path: str, data: bytes) -> int:
        provider = self._providers[self._primary_tier]
        return await provider.write(path, data)

    async def exists_anywhere(self, path: str) -> bool:
        for tier_id, _ in self.sorted_tiers():
            provider = self._providers.get(tier_id)
            if provider is None:
                continue
            if await provider.exists(path):
                return True
        return False

    async def delete_from_all(self, path: str) -> bool:
        found = False
        for tier_id, _ in self.sorted_tiers():
            provider = self._providers.get(tier_id)
            if provider and await provider.exists(path):
                await provider.delete(path)
                found = True
        return found
