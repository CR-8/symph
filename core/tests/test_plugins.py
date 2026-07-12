from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from symph.database.base import Base
from symph.database.models.plugin import Plugin
from symph.plugins.capabilities import Capability
from symph.plugins.discovery import discover_plugins
from symph.plugins.manifest import PluginManifest
from symph.plugins.registry import CapabilityRegistry
from symph.plugins.sandbox import CAPABILITY_PERMISSIONS
from symph.plugins.api.v1 import API_VERSION


class TestCapability:
    def test_enum_values(self) -> None:
        assert Capability.STORAGE.value == "storage"
        assert Capability.AUTHENTICATION.value == "auth"
        assert Capability.METADATA.value == "metadata"
        assert Capability.STREAMING.value == "streaming"
        assert Capability.AI_EMBEDDING.value == "ai.embedding"

    def test_known_capabilities(self) -> None:
        assert len(Capability) >= 20


class TestAPIVersion:
    def test_version_format(self) -> None:
        major, minor = API_VERSION.split(".")
        assert major == "1"
        assert minor == "0"


class TestPluginManifest:
    def test_minimal_manifest(self) -> None:
        manifest = PluginManifest(id="test-plugin", name="Test", version="1.0.0")
        assert manifest.id == "test-plugin"
        assert manifest.name == "Test"
        assert manifest.version == "1.0.0"
        assert manifest.api_version == "1.0"
        assert manifest.capabilities == []

    def test_full_manifest(self) -> None:
        manifest = PluginManifest(
            id="s3-storage",
            name="S3 Storage",
            version="1.0.0",
            description="S3 storage backend",
            author="Symph Team",
            license="MIT",
            entry="plugin.py",
            capabilities=["storage", "metadata"],
            permissions=["network:outbound"],
            events_subscribed=["StorageTierChanged"],
            events_emitted=["StorageMigrationProgress"],
            config_schema={"type": "object", "properties": {"bucket": {"type": "string"}}},
        )
        assert manifest.capabilities == ["storage", "metadata"]
        assert manifest.permissions == ["network:outbound"]
        assert manifest.config_schema["properties"]["bucket"]["type"] == "string"

    def test_from_file(self, tmp_path: Path) -> None:
        manifest_dir = tmp_path / "myplugin"
        manifest_dir.mkdir()
        manifest_file = manifest_dir / "manifest.json"
        manifest_file.write_text(json.dumps({
            "id": "file-plugin",
            "name": "File Plugin",
            "version": "0.1.0",
            "capabilities": ["storage"],
        }))
        manifest = PluginManifest.from_file(manifest_file)
        assert manifest.id == "file-plugin"
        assert manifest.source_path == manifest_file
        assert manifest.plugin_dir == manifest_dir
        assert manifest.entry_path == manifest_dir / "plugin.py"

    def test_api_version_mismatch(self) -> None:
        with pytest.raises(ValueError, match="API"):
            PluginManifest(id="bad", name="Bad", version="1.0", api_version="2.0")

    def test_entry_path_none_when_no_source(self) -> None:
        manifest = PluginManifest(id="test", name="Test", version="1.0")
        assert manifest.entry_path is None
        assert manifest.plugin_dir is None
        assert manifest.source_path is None


class TestCapabilityRegistry:
    @pytest.fixture
    def registry(self) -> CapabilityRegistry:
        return CapabilityRegistry()

    def test_register_and_get_first(self, registry: CapabilityRegistry) -> None:
        registry.register("p1", Capability.STORAGE, object())
        registry.register("p2", Capability.STORAGE, object())
        assert registry.get_first(Capability.STORAGE) is not None

    def test_get_all(self, registry: CapabilityRegistry) -> None:
        p1 = object()
        p2 = object()
        registry.register("p1", Capability.METADATA, p1)
        registry.register("p2", Capability.METADATA, p2)
        all_providers = registry.get_all(Capability.METADATA)
        assert len(all_providers) == 2
        assert p1 in all_providers
        assert p2 in all_providers

    def test_get_nonexistent(self, registry: CapabilityRegistry) -> None:
        assert registry.get_first(Capability.STORAGE) is None
        assert registry.get_all(Capability.STORAGE) == []

    def test_has_capability(self, registry: CapabilityRegistry) -> None:
        registry.register("p1", Capability.STORAGE, object())
        assert registry.has_capability("p1", Capability.STORAGE) is True
        assert registry.has_capability("p2", Capability.STORAGE) is False

    def test_unregister(self, registry: CapabilityRegistry) -> None:
        registry.register("p1", Capability.STORAGE, object())
        registry.unregister("p1")
        assert registry.get_first(Capability.STORAGE) is None

    def test_get_plugin_capabilities(self, registry: CapabilityRegistry) -> None:
        registry.register("p1", Capability.STORAGE, object())
        registry.register("p1", Capability.METADATA, object())
        registry.register("p2", Capability.STREAMING, object())
        caps = registry.get_plugin_capabilities("p1")
        assert Capability.STORAGE in caps
        assert Capability.METADATA in caps
        assert Capability.STREAMING not in caps

    def test_get_plugins_for_capability(self, registry: CapabilityRegistry) -> None:
        registry.register("p1", Capability.STORAGE, object())
        registry.register("p2", Capability.STORAGE, object())
        plugins = registry.get_plugins_for_capability(Capability.STORAGE)
        assert "p1" in plugins
        assert "p2" in plugins

    def test_all_capabilities(self, registry: CapabilityRegistry) -> None:
        registry.register("p1", Capability.STORAGE, object())
        registry.register("p1", Capability.METADATA, object())
        assert Capability.STORAGE in registry.all_capabilities
        assert Capability.METADATA in registry.all_capabilities
        assert Capability.STREAMING not in registry.all_capabilities


class TestDiscovery:
    def test_discover_empty_dir(self, tmp_path: Path) -> None:
        manifests = discover_plugins([tmp_path])
        assert manifests == []

    def test_discover_single_plugin(self, tmp_path: Path) -> None:
        plugin_dir = tmp_path / "my-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "manifest.json").write_text(json.dumps({
            "id": "my-plugin",
            "name": "My Plugin",
            "version": "1.0.0",
        }))
        manifests = discover_plugins([tmp_path])
        assert len(manifests) == 1
        assert manifests[0].id == "my-plugin"

    def test_discover_multiple_plugins(self, tmp_path: Path) -> None:
        for name in ["plugin-a", "plugin-b"]:
            d = tmp_path / name
            d.mkdir()
            (d / "manifest.json").write_text(json.dumps({
                "id": name,
                "name": name,
                "version": "1.0.0",
            }))
        manifests = discover_plugins([tmp_path])
        assert len(manifests) == 2

    def test_discover_skips_duplicate_ids(self, tmp_path: Path) -> None:
        for name in ["dup", "dup"]:
            d = tmp_path / name
            d.mkdir(exist_ok=True)
            (d / "manifest.json").write_text(json.dumps({
                "id": "same-id",
                "name": name,
                "version": "1.0.0",
            }))
        manifests = discover_plugins([tmp_path])
        assert len(manifests) == 1

    def test_discover_skips_invalid_manifests(self, tmp_path: Path) -> None:
        d = tmp_path / "bad-plugin"
        d.mkdir()
        (d / "manifest.json").write_text("not valid json")
        manifests = discover_plugins([tmp_path])
        assert manifests == []


class TestSandbox:
    def test_capability_permissions(self) -> None:
        assert Capability.STORAGE in CAPABILITY_PERMISSIONS
        assert Capability.AI_EMBEDDING in CAPABILITY_PERMISSIONS
        assert Capability.WEBHOOK in CAPABILITY_PERMISSIONS

    def test_permission_details(self) -> None:
        perms = CAPABILITY_PERMISSIONS[Capability.STORAGE]
        assert ("filesystem_read", "{data_dir}") in perms
        assert ("filesystem_write", "{plugin_data_dir}") in perms


class TestPluginModel:
    async def test_create_plugin(self, session: AsyncSession) -> None:
        plugin = Plugin(
            name="test-plugin",
            version="1.0.0",
            description="A test plugin",
            author="Test Author",
            enabled=False,
            capabilities=["storage"],
        )
        session.add(plugin)
        await session.commit()
        assert plugin.id is not None
        assert plugin.name == "test-plugin"

    async def test_plugin_defaults(self, session: AsyncSession) -> None:
        plugin = Plugin(name="defaults-test", version="0.1.0")
        session.add(plugin)
        await session.commit()
        assert plugin.enabled is False
        assert plugin.capabilities is None
        assert plugin.config is None
        assert plugin.installed_at is not None

    async def test_plugin_unique_name(self, session: AsyncSession) -> None:
        p1 = Plugin(name="unique-test", version="1.0")
        session.add(p1)
        await session.commit()
        p2 = Plugin(name="unique-test", version="2.0")
        session.add(p2)
        with pytest.raises(Exception):
            await session.commit()
        await session.rollback()

    async def test_plugin_config_json(self, session: AsyncSession) -> None:
        config = {"endpoint": "https://s3.example.com", "bucket": "media"}
        plugin = Plugin(name="config-test", version="1.0", config=config)
        session.add(plugin)
        await session.commit()
        await session.refresh(plugin)
        assert plugin.config == config


@pytest.fixture
async def session():
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as s:
        yield s
    await engine.dispose()
