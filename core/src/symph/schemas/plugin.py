from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel

from symph.schemas.common import OrmBase


class PluginResponse(OrmBase):
    name: str
    version: str
    description: str | None = None
    author: str | None = None
    homepage: str | None = None
    enabled: bool = False
    capabilities: list[str] | None = None
    config: dict[str, Any] | None = None
    installed_at: datetime | None = None
    updated_at: datetime | None = None


class PluginCreate(BaseModel):
    name: str
    version: str
    description: str | None = None
    author: str | None = None
    homepage: str | None = None
    capabilities: list[str] | None = None
    config: dict[str, Any] | None = None


class PluginUpdate(BaseModel):
    enabled: bool | None = None
    config: dict[str, Any] | None = None
