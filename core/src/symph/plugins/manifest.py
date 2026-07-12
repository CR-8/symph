from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator

from symph.plugins.api.v1 import API_VERSION


class PluginManifest(BaseModel):
    id: str
    name: str
    version: str
    api_version: str = API_VERSION
    symph_version: str = ">=0.1.0"
    description: str = ""
    author: str = ""
    license: str = ""
    entry: str = "plugin.py"
    capabilities: list[str] = Field(default_factory=list)
    config_schema: dict[str, Any] = Field(default_factory=dict)
    permissions: list[str] = Field(default_factory=list)
    events_subscribed: list[str] = Field(default_factory=list)
    events_emitted: list[str] = Field(default_factory=list)
    _source_path: Path | None = None

    @field_validator("api_version")
    @classmethod
    def _check_api_compat(cls, v: str) -> str:
        core_major = int(API_VERSION.split(".")[0])
        plugin_major = int(v.split(".")[0])
        if plugin_major != core_major:
            msg = (
                f"Plugin requires API v{v}, "
                f"core provides API v{API_VERSION}"
            )
            raise ValueError(msg)
        return v

    @classmethod
    def from_file(cls, path: Path) -> PluginManifest:
        import json
        data = json.loads(path.read_text(encoding="utf-8"))
        manifest = cls.model_validate(data)
        manifest._source_path = path
        return manifest

    @property
    def source_path(self) -> Path | None:
        return self._source_path

    @property
    def plugin_dir(self) -> Path | None:
        if self._source_path:
            return self._source_path.parent
        return None

    @property
    def entry_path(self) -> Path | None:
        if self.plugin_dir:
            return self.plugin_dir / self.entry
        return None
