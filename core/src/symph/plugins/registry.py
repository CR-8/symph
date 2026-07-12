from __future__ import annotations

import logging
from typing import Any

from symph.plugins.capabilities import Capability

_logger = logging.getLogger(__name__)


class CapabilityRegistry:
    def __init__(self) -> None:
        self._providers: dict[Capability, list[tuple[str, Any]]] = {}

    def register(self, plugin_id: str, capability: Capability, provider: Any) -> None:
        if capability not in self._providers:
            self._providers[capability] = []
        self._providers[capability].append((plugin_id, provider))
        _logger.debug("Plugin %s registered capability %s", plugin_id, capability.value)

    def unregister(self, plugin_id: str) -> None:
        for cap in list(self._providers.keys()):
            self._providers[cap] = [
                (pid, p) for pid, p in self._providers[cap] if pid != plugin_id
            ]

    def get_first(self, capability: Capability) -> Any | None:
        providers = self._providers.get(capability)
        if providers:
            return providers[0][1]
        return None

    def get_all(self, capability: Capability) -> list[Any]:
        return [p for _, p in self._providers.get(capability, [])]

    def has_capability(self, plugin_id: str, capability: Capability) -> bool:
        providers = self._providers.get(capability, [])
        return any(pid == plugin_id for pid, _ in providers)

    def get_plugin_capabilities(self, plugin_id: str) -> list[Capability]:
        result: list[Capability] = []
        for cap, providers in self._providers.items():
            if any(pid == plugin_id for pid, _ in providers):
                result.append(cap)
        return result

    def get_plugins_for_capability(self, capability: Capability) -> list[str]:
        return [pid for pid, _ in self._providers.get(capability, [])]

    @property
    def all_capabilities(self) -> set[Capability]:
        return set(self._providers.keys())
