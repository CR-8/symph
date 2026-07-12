from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from symph.api.errors import NotFoundError, ServiceUnavailableError
from symph.events.bus import IEventBus
from symph.events.types import event, EVENT_TYPES
from symph.plugins.capabilities import Capability
from symph.plugins.discovery import discover_plugins
from symph.plugins.loader import load_plugin
from symph.plugins.manifest import PluginManifest
from symph.plugins.registry import CapabilityRegistry
from symph.config.settings import SymphConfig

_logger = logging.getLogger(__name__)


class PluginInstance:
    def __init__(self, manifest: PluginManifest, instance: Any | None = None) -> None:
        self.manifest = manifest
        self.instance = instance
        self.state: str = "discovered"
        self.config: dict[str, Any] = {}


class PluginManager:
    def __init__(
        self,
        cfg: SymphConfig,
        registry: CapabilityRegistry | None = None,
        event_bus: IEventBus | None = None,
    ) -> None:
        self._cfg = cfg
        self._registry = registry or CapabilityRegistry()
        self._event_bus = event_bus
        self._plugins: dict[str, PluginInstance] = {}

    async def discover(self, plugin_dirs: list[Path] | None = None) -> list[PluginManifest]:
        dirs = plugin_dirs or self._resolve_plugin_dirs()
        manifests = discover_plugins(dirs)
        for m in manifests:
            if m.id not in self._plugins:
                self._plugins[m.id] = PluginInstance(m)
                _logger.info("Discovered plugin %s v%s", m.id, m.version)
        return manifests

    def get_plugin(self, plugin_id: str) -> PluginInstance:
        plugin = self._plugins.get(plugin_id)
        if plugin is None:
            raise NotFoundError(f"Plugin {plugin_id} not found")
        return plugin

    def list_plugins(self) -> list[PluginInstance]:
        return list(self._plugins.values())

    async def load(self, plugin_id: str) -> PluginInstance:
        plugin = self.get_plugin(plugin_id)
        instance = load_plugin(plugin.manifest)
        if instance is None:
            msg = f"Failed to load plugin {plugin_id}"
            raise ServiceUnavailableError(msg)
        plugin.instance = instance
        plugin.state = "loaded"
        _logger.info("Loaded plugin %s", plugin_id)
        return plugin

    async def enable(self, plugin_id: str) -> PluginInstance:
        plugin = self.get_plugin(plugin_id)
        if plugin.state != "loaded":
            await self.load(plugin_id)
        plugin.state = "enabled"
        _logger.info("Enabled plugin %s", plugin_id)
        if self._event_bus:
            await self._event_bus.publish(event(
                EVENT_TYPES.PluginEnabled,
                source="plugin_manager",
                data={"plugin_id": plugin_id},
            ))
        return plugin

    async def disable(self, plugin_id: str) -> PluginInstance:
        plugin = self.get_plugin(plugin_id)
        plugin.state = "disabled"
        _logger.info("Disabled plugin %s", plugin_id)
        if self._event_bus:
            await self._event_bus.publish(event(
                EVENT_TYPES.PluginDisabled,
                source="plugin_manager",
                data={"plugin_id": plugin_id},
            ))
        return plugin

    async def remove(self, plugin_id: str) -> None:
        if plugin_id not in self._plugins:
            raise NotFoundError(f"Plugin {plugin_id} not found")
        plugin = self._plugins[plugin_id]
        if plugin.instance is not None:
            self._registry.unregister(plugin_id)
        del self._plugins[plugin_id]
        _logger.info("Removed plugin %s", plugin_id)
        if self._event_bus:
            await self._event_bus.publish(event(
                EVENT_TYPES.PluginRemoved,
                source="plugin_manager",
                data={"plugin_id": plugin_id},
            ))

    def get_provider(self, capability: Capability) -> Any | None:
        return self._registry.get_first(capability)

    def get_all_providers(self, capability: Capability) -> list[Any]:
        return self._registry.get_all(capability)

    def _resolve_plugin_dirs(self) -> list[Path]:
        dirs: list[Path] = []
        if self._cfg.plugins.directory:
            dirs.append(Path(self._cfg.plugins.directory))
        return dirs
