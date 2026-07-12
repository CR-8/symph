from __future__ import annotations

import logging
from dataclasses import dataclass

from symph.events.bus import IEventBus
from symph.events.types import event, EVENT_TYPES
from symph.storage.interfaces import IStorageProvider, StorageTier
from symph.storage.scoring import ScoredItem, ScoringEngine

_logger = logging.getLogger(__name__)


@dataclass
class MigrationAction:
    item_id: str
    file_path: str
    source_tier: str
    target_tier: str
    reason: str
    size: int = 0


class MigrationScheduler:
    def __init__(
        self,
        tiers: dict[str, StorageTier],
        providers: dict[str, IStorageProvider],
        scoring: ScoringEngine | None = None,
        event_bus: IEventBus | None = None,
    ) -> None:
        self._tiers = tiers
        self._providers = providers
        self._scoring = scoring or ScoringEngine()
        self._event_bus = event_bus

    def sorted_tiers_by_priority(self) -> list[tuple[str, StorageTier]]:
        return sorted(self._tiers.items(), key=lambda x: x[1].priority)

    def _find_target_tier(self, current_id: str, direction: str) -> str | None:
        sorted_tiers = self.sorted_tiers_by_priority()
        indices = {tier_id: i for i, (tier_id, _) in enumerate(sorted_tiers)}
        idx = indices.get(current_id)
        if idx is None:
            return None
        if direction == "up" and idx > 0:
            target = sorted_tiers[idx - 1][0]
            if self._tiers[target].is_cache:
                if idx > 1:
                    return sorted_tiers[idx - 2][0]
                return None
            return target
        if direction == "down" and idx < len(sorted_tiers) - 1:
            return sorted_tiers[idx + 1][0]
        return None

    async def evaluate(self, items: list[ScoredItem]) -> list[MigrationAction]:
        actions: list[MigrationAction] = []
        for item in items:
            if item.is_pinned:
                continue

            if self._scoring.should_promote(item):
                target = self._find_target_tier(item.current_tier, "up")
                if target and target != item.current_tier:
                    actions.append(MigrationAction(
                        item_id=item.item_id,
                        file_path="",
                        source_tier=item.current_tier,
                        target_tier=target,
                        reason=f"Promote: score={item.score:.2f} > {ScoringEngine.PROMOTE_THRESHOLD}",
                        size=item.size,
                    ))

            elif self._scoring.should_demote(item):
                target = self._find_target_tier(item.current_tier, "down")
                if target and target != item.current_tier:
                    actions.append(MigrationAction(
                        item_id=item.item_id,
                        file_path="",
                        source_tier=item.current_tier,
                        target_tier=target,
                        reason=f"Demote: score={item.score:.2f} < {ScoringEngine.DEMOTE_THRESHOLD}",
                        size=item.size,
                    ))

        return actions

    async def execute_migration(self, action: MigrationAction) -> bool:
        source_provider = self._providers.get(action.source_tier)
        target_provider = self._providers.get(action.target_tier)
        if source_provider is None or target_provider is None:
            _logger.warning("Missing provider for migration %s → %s", action.source_tier, action.target_tier)
            return False

        path = action.file_path
        try:
            data = b"".join([chunk async for chunk in source_provider.read(path)])
            await target_provider.write(path, data)
            await source_provider.delete(path)

            if self._event_bus:
                await self._event_bus.publish(event(
                    EVENT_TYPES.StorageTierChanged,
                    source="migration_scheduler",
                    data={
                        "item_id": action.item_id,
                        "source_tier": action.source_tier,
                        "target_tier": action.target_tier,
                        "size": action.size,
                    },
                ))
            return True
        except Exception:
            _logger.exception("Migration failed for %s (%s → %s)", path, action.source_tier, action.target_tier)
            if self._event_bus:
                await self._event_bus.publish(event(
                    EVENT_TYPES.StorageMigrationFailed,
                    source="migration_scheduler",
                    data={
                        "item_id": action.item_id,
                        "source_tier": action.source_tier,
                        "target_tier": action.target_tier,
                        "error": "See logs",
                    },
                ))
            return False
