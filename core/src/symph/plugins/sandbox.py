from __future__ import annotations

import asyncio
import logging
from typing import Any

from symph.plugins.capabilities import Capability

_logger = logging.getLogger(__name__)

CAPABILITY_PERMISSIONS: dict[Capability, set[tuple[str, Any]]] = {
    Capability.STORAGE: {("filesystem_read", "{data_dir}"), ("filesystem_write", "{plugin_data_dir}")},
    Capability.AUTHENTICATION: {("database_read", "users")},
    Capability.METADATA: {("network_outbound", 443), ("database_read", "media_items")},
    Capability.STREAMING: {("network_outbound", 443)},
    Capability.AI_EMBEDDING: {("memory", 1024), ("cpu", 2)},
    Capability.AI_LLM: {("memory", 4096), ("gpu", True), ("network_outbound", 443)},
    Capability.IMPORT: {("filesystem_read", "*")},
    Capability.EXPORT: {("filesystem_write", "*")},
    Capability.WEBHOOK: {("network_outbound", 443), ("network_outbound", 80)},
    Capability.NOTIFICATION: {("network_outbound", 443)},
    Capability.SYNC: {("network_outbound", 443), ("database_read", "*"), ("database_write", "*")},
}


async def run_in_sandbox(
    plugin_id: str,
    fn: Any,
    args: dict[str, Any],
    timeout: int = 30,
) -> Any:
    _logger.debug("Running %s.%s in sandbox (timeout=%ds)", plugin_id, fn, timeout)

    loop = asyncio.get_running_loop()

    def _run() -> Any:
        return fn(args)

    try:
        result = await asyncio.wait_for(
            loop.run_in_executor(None, _run),
            timeout=timeout,
        )
        return result
    except TimeoutError:
        msg = f"Plugin {plugin_id} timed out after {timeout}s"
        raise TimeoutError(msg) from None
