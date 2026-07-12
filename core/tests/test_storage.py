from __future__ import annotations

import os
from pathlib import Path

import pytest

from symph.storage.interfaces import StorageTier
from symph.storage.scoring import ScoredItem, ScoringEngine
from symph.storage.router import TierRouter
from symph.storage.migration import MigrationScheduler, MigrationAction
from symph.storage.providers.local import LocalStorageProvider
from symph.storage.providers.memory import MemoryCacheProvider


class TestStorageTier:
    def test_tier_creation(self) -> None:
        t = StorageTier(id="ssd", label="Local SSD", priority=1, cost_per_gb=0.10, read_latency_ms=0.1)
        assert t.id == "ssd"
        assert t.priority == 1
        assert not t.is_cache
        assert not t.requires_network

    def test_cache_tier(self) -> None:
        t = StorageTier(id="ram", label="RAM Cache", priority=0, is_cache=True)
        assert t.is_cache

    def test_network_tier(self) -> None:
        t = StorageTier(id="s3", label="Object Storage", priority=4, requires_network=True)
        assert t.requires_network


class TestScoredItem:
    def test_pinned_items_max_score(self) -> None:
        item = ScoredItem(item_id="1", size=1000, current_tier="ssd", is_pinned=True)
        assert item.score == 1.0

    def test_recently_accessed_scores_high(self) -> None:
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        recent = ScoredItem(
            item_id="1", size=1000, current_tier="hdd",
            last_accessed=now - timedelta(seconds=10),
            access_count=50,
            is_favorite=True,
            rating=4.5,
            created_at=now - timedelta(days=30),
        )
        old = ScoredItem(
            item_id="2", size=1000, current_tier="hdd",
            last_accessed=now - timedelta(days=90),
            access_count=1,
            is_favorite=False,
            rating=1.0,
            created_at=now - timedelta(days=365),
        )
        assert recent.score > old.score

    def test_favorite_bonus(self) -> None:
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        fav = ScoredItem(
            item_id="1", size=1000, current_tier="hdd",
            last_accessed=now - timedelta(hours=1),
            access_count=10, is_favorite=True, rating=3.0,
            created_at=now - timedelta(days=10),
        )
        no_fav = ScoredItem(
            item_id="2", size=1000, current_tier="hdd",
            last_accessed=now - timedelta(hours=1),
            access_count=10, is_favorite=False, rating=3.0,
            created_at=now - timedelta(days=10),
        )
        assert fav.score > no_fav.score


class TestScoringEngine:
    def test_should_promote_high_score(self) -> None:
        engine = ScoringEngine()
        item = ScoredItem(item_id="1", size=1000, current_tier="hdd",
                          last_accessed=None, access_count=999, is_favorite=True,
                          rating=5.0, is_pinned=False)
        assert engine.should_promote(item)

    def test_should_not_promote_low_score(self) -> None:
        engine = ScoringEngine()
        item = ScoredItem(item_id="1", size=1000, current_tier="ssd",
                          last_accessed=None, access_count=0, is_favorite=False,
                          rating=None, is_pinned=False)
        assert not engine.should_promote(item)

    def test_pinned_not_demoted(self) -> None:
        engine = ScoringEngine()
        item = ScoredItem(item_id="1", size=1000, current_tier="ssd", is_pinned=True)
        assert not engine.should_demote(item)


class TestLocalStorageProvider:
    @pytest.fixture
    def provider(self, tmp_path: Path) -> LocalStorageProvider:
        return LocalStorageProvider(str(tmp_path))

    async def test_write_and_read(self, provider: LocalStorageProvider) -> None:
        written = await provider.write("test.txt", b"hello world")
        assert written == 11
        data = b"".join([chunk async for chunk in provider.read("test.txt")])
        assert data == b"hello world"

    async def test_exists(self, provider: LocalStorageProvider) -> None:
        assert await provider.exists("nonexistent.txt") is False
        await provider.write("exists.txt", b"data")
        assert await provider.exists("exists.txt") is True

    async def test_delete(self, provider: LocalStorageProvider) -> None:
        await provider.write("delete.txt", b"data")
        assert await provider.delete("delete.txt") is True
        assert await provider.delete("delete.txt") is False

    async def test_size(self, provider: LocalStorageProvider) -> None:
        await provider.write("size.txt", b"12345")
        assert await provider.size("size.txt") == 5

    async def test_list_files(self, provider: LocalStorageProvider) -> None:
        await provider.write("a.txt", b"a")
        await provider.write("sub/b.txt", b"b")
        files = await provider.list_files()
        assert "a.txt" in files
        assert "sub/b.txt" in files

    async def test_total_used(self, provider: LocalStorageProvider) -> None:
        await provider.write("f1.txt", b"12345")
        await provider.write("f2.txt", b"12345")
        used = await provider.total_used()
        assert used >= 10

    async def test_path_traversal_blocked(self, provider: LocalStorageProvider) -> None:
        with pytest.raises(PermissionError):
            async for _ in provider.read("../etc/passwd"):
                pass


class TestMemoryCacheProvider:
    @pytest.fixture
    def cache(self) -> MemoryCacheProvider:
        return MemoryCacheProvider(max_size=1024)

    async def test_write_and_read(self, cache: MemoryCacheProvider) -> None:
        await cache.write("item.mp3", b"audio data")
        data = b"".join([chunk async for chunk in cache.read("item.mp3")])
        assert data == b"audio data"

    async def test_missing_file(self, cache: MemoryCacheProvider) -> None:
        with pytest.raises(FileNotFoundError):
            async for _ in cache.read("missing.txt"):
                pass

    async def test_delete(self, cache: MemoryCacheProvider) -> None:
        await cache.write("item.txt", b"data")
        assert await cache.delete("item.txt") is True
        assert await cache.delete("item.txt") is False

    async def test_eviction(self, cache: MemoryCacheProvider) -> None:
        cache = MemoryCacheProvider(max_size=50)
        await cache.write("a.txt", b"a" * 30)
        await cache.write("b.txt", b"b" * 30)
        await cache.write("c.txt", b"c" * 30)
        assert await cache.exists("a.txt") is False
        assert await cache.exists("c.txt") is True

    async def test_exists(self, cache: MemoryCacheProvider) -> None:
        await cache.write("present.txt", b"data")
        assert await cache.exists("present.txt") is True
        assert await cache.exists("absent.txt") is False

    async def test_total_used(self, cache: MemoryCacheProvider) -> None:
        await cache.write("f1.txt", b"12345")
        used = await cache.total_used()
        assert used == 5

    async def test_capacity(self, cache: MemoryCacheProvider) -> None:
        cap = await cache.total_capacity()
        assert cap == 1024


class TestTierRouter:
    @pytest.fixture
    def router(self) -> TierRouter:
        tiers = {
            "ssd": StorageTier(id="ssd", label="SSD", priority=1),
            "hdd": StorageTier(id="hdd", label="HDD", priority=2),
        }
        return TierRouter(tiers)

    async def test_register_and_get_provider(self, router: TierRouter) -> None:
        provider = LocalStorageProvider(str(Path(os.devnull).parent))
        router.register_provider("ssd", provider)
        assert router.get_provider("ssd") is provider

    async def test_sorted_tiers(self, router: TierRouter) -> None:
        sorted_tiers = router.sorted_tiers()
        assert sorted_tiers[0][0] == "ssd"
        assert sorted_tiers[1][0] == "hdd"

    async def test_write_to_primary(self, tmp_path: Path, router: TierRouter) -> None:
        provider = LocalStorageProvider(str(tmp_path))
        router.register_provider("ssd", provider)
        router.set_primary("ssd")
        written = await router.write_to_primary("test.txt", b"data")
        assert written == 4

    async def test_exists_anywhere(self, tmp_path: Path, router: TierRouter) -> None:
        provider = LocalStorageProvider(str(tmp_path))
        router.register_provider("ssd", provider)
        assert await router.exists_anywhere("nonexistent") is False
        await provider.write("exists.txt", b"data")
        assert await router.exists_anywhere("exists.txt") is True


class TestMigrationScheduler:
    @pytest.fixture
    def scheduler(self) -> MigrationScheduler:
        tiers = {
            "ssd": StorageTier(id="ssd", label="SSD", priority=1),
            "hdd": StorageTier(id="hdd", label="HDD", priority=2),
            "cold": StorageTier(id="cold", label="Cold", priority=3, requires_network=True),
        }
        return MigrationScheduler(tiers, providers={})

    def test_evaluate_promotion(self, scheduler: MigrationScheduler) -> None:
        items = [
            ScoredItem(item_id="1", size=1000, current_tier="hdd",
                       access_count=999, is_favorite=True, rating=5.0),
        ]
        import asyncio
        actions = asyncio.run(scheduler.evaluate(items))
        assert len(actions) > 0
        assert actions[0].source_tier == "hdd"
        assert actions[0].target_tier == "ssd"

    def test_evaluate_demotion(self, scheduler: MigrationScheduler) -> None:
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        items = [
            ScoredItem(item_id="1", size=1000, current_tier="ssd",
                       last_accessed=now - timedelta(days=365),
                       access_count=0, is_favorite=False, rating=None,
                       created_at=now - timedelta(days=365)),
        ]
        import asyncio
        actions = asyncio.run(scheduler.evaluate(items))
        assert len(actions) > 0
        assert actions[0].source_tier == "ssd"
        assert actions[0].target_tier == "hdd"

    def test_pinned_not_migrated(self, scheduler: MigrationScheduler) -> None:
        items = [
            ScoredItem(item_id="1", size=1000, current_tier="ssd",
                       is_pinned=True, access_count=0),
        ]
        import asyncio
        actions = asyncio.run(scheduler.evaluate(items))
        assert len(actions) == 0

    def test_find_target_tier_up(self, scheduler: MigrationScheduler) -> None:
        target = scheduler._find_target_tier("hdd", "up")
        assert target == "ssd"

    def test_find_target_tier_down(self, scheduler: MigrationScheduler) -> None:
        target = scheduler._find_target_tier("hdd", "down")
        assert target == "cold"

    def test_find_target_tier_top(self, scheduler: MigrationScheduler) -> None:
        target = scheduler._find_target_tier("ssd", "up")
        assert target is None

    def test_find_target_tier_bottom(self, scheduler: MigrationScheduler) -> None:
        target = scheduler._find_target_tier("cold", "down")
        assert target is None


class TestMigrationSchedulerWithProviders:
    @pytest.fixture
    async def scheduler_with_providers(self, tmp_path: Path):
        ssd_root = tmp_path / "ssd"
        hdd_root = tmp_path / "hdd"
        ssd_root.mkdir()
        hdd_root.mkdir()

        ssd = LocalStorageProvider(str(ssd_root))
        hdd = LocalStorageProvider(str(hdd_root))

        tiers = {
            "ssd": StorageTier(id="ssd", label="SSD", priority=1),
            "hdd": StorageTier(id="hdd", label="HDD", priority=2),
        }
        providers = {"ssd": ssd, "hdd": hdd}
        scheduler = MigrationScheduler(tiers, providers)
        return scheduler, ssd_root, hdd_root, ssd, hdd

    async def test_execute_migration(self, scheduler_with_providers) -> None:
        scheduler, ssd_root, hdd_root, ssd, hdd = scheduler_with_providers

        await hdd.write("migrate.txt", b"migration data")
        assert await hdd.exists("migrate.txt") is True

        action = MigrationAction(
            item_id="1",
            file_path="migrate.txt",
            source_tier="hdd",
            target_tier="ssd",
            reason="test",
            size=14,
        )
        result = await scheduler.execute_migration(action)
        assert result is True
        assert await hdd.exists("migrate.txt") is False
        assert await ssd.exists("migrate.txt") is True
