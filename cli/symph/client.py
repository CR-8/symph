from __future__ import annotations

from typing import Any, cast

import httpx

from symph.config import read_config


class SymphClient:
    def __init__(self, base_url: str | None = None) -> None:
        if base_url is None:
            cfg = read_config()
            host = cfg.get("server", {}).get("host", "127.0.0.1")
            port = cfg.get("server", {}).get("port", 8000)
            base_url = f"http://{host}:{port}"
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(base_url=self.base_url)

    async def health(self) -> dict[str, Any]:
        r = await self._client.get("/api/v1/admin/health")
        r.raise_for_status()
        return cast("dict[str, Any]", r.json())

    async def close(self) -> None:
        await self._client.aclose()
