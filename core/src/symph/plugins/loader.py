from __future__ import annotations

import importlib.util
import logging
from typing import Any

from symph.plugins.manifest import PluginManifest
from symph.plugins.registry import CapabilityRegistry

_logger = logging.getLogger(__name__)


def load_plugin(manifest: PluginManifest) -> Any | None:
    entry = manifest.entry_path
    if entry is None or not entry.is_file():
        _logger.warning("Plugin entry point not found: %s", entry)
        return None

    try:
        spec = importlib.util.spec_from_file_location(
            manifest.id.replace(".", "_"), str(entry),
        )
        if spec is None or spec.loader is None:
            _logger.warning("Failed to create module spec for %s", manifest.id)
            return None

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        if not hasattr(module, "register_capabilities"):
            _logger.warning(
                "Plugin %s has no register_capabilities() function", manifest.id,
            )
            return None

        registry = CapabilityRegistry()
        plugin_instance = module.register_capabilities(registry)
        return plugin_instance
    except Exception:
        _logger.exception("Failed to load plugin %s", manifest.id)
        return None
