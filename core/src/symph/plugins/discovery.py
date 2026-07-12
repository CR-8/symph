from __future__ import annotations

import logging
from pathlib import Path

from symph.plugins.manifest import PluginManifest

_logger = logging.getLogger(__name__)


def discover_plugins(plugin_dirs: list[Path]) -> list[PluginManifest]:
    manifests: list[PluginManifest] = []
    seen_ids: set[str] = set()

    for directory in plugin_dirs:
        if not directory.is_dir():
            continue
        for manifest_file in _find_manifests(directory):
            try:
                manifest = PluginManifest.from_file(manifest_file)
                if manifest.id in seen_ids:
                    _logger.warning(
                        "Duplicate plugin ID %s (from %s), skipping",
                        manifest.id, manifest_file,
                    )
                    continue
                manifests.append(manifest)
                seen_ids.add(manifest.id)
                _logger.debug("Discovered plugin %s v%s", manifest.id, manifest.version)
            except Exception:
                _logger.exception("Failed to load manifest %s", manifest_file)

    return manifests


def _find_manifests(directory: Path) -> list[Path]:
    results: list[Path] = []
    for child in directory.iterdir():
        if child.is_dir():
            manifest = child / "manifest.json"
            if manifest.is_file():
                results.append(manifest)
    return results
