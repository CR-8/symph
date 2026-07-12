from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class ScoredItem:
    item_id: str
    size: int
    current_tier: str
    last_accessed: datetime | None = None
    access_count: int = 0
    is_favorite: bool = False
    rating: float | None = None
    created_at: datetime | None = None
    is_pinned: bool = False

    @property
    def score(self) -> float:
        if self.is_pinned:
            return 1.0

        now = datetime.now(timezone.utc)

        last = self.last_accessed or now
        days_since_access = (now - last).total_seconds() / 86400.0
        recency = 1.0 / (days_since_access + 1.0)

        frequency = min(self.access_count / 100.0, 1.0)

        importance = 0.5
        if self.rating is not None:
            importance += 0.5 * (self.rating / 5.0)
        if self.is_favorite:
            importance = min(importance + 0.3, 1.0)

        created = self.created_at or now
        days_since_added = (now - created).total_seconds() / 86400.0
        freshness = 1.0 / (days_since_added + 1.0)

        return (
            0.35 * recency
            + 0.25 * frequency
            + 0.20 * importance
            + 0.10 * freshness
        )


class ScoringEngine:
    PROMOTE_THRESHOLD = 0.7
    DEMOTE_THRESHOLD = 0.3

    def should_promote(self, item: ScoredItem) -> bool:
        return item.score > self.PROMOTE_THRESHOLD and not item.is_pinned

    def should_demote(self, item: ScoredItem) -> bool:
        return item.score < self.DEMOTE_THRESHOLD and not item.is_pinned
