from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import tomli
import tomli_w


class ConfigFileManager:
    CONFIG_FILE_NAME = "config.toml"

    def get_config_path(self) -> Path:
        env_path = os.environ.get("SYMPH_CONFIG")
        if env_path:
            return Path(env_path).expanduser().resolve()
        return Path.home() / ".symph" / self.CONFIG_FILE_NAME

    def read_config(self) -> dict[str, Any]:
        path = self.get_config_path()
        if not path.is_file():
            return {}
        with path.open("rb") as f:
            return tomli.load(f)

    def write_config(self, config: dict[str, Any]) -> None:
        path = self.get_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as f:
            tomli_w.dump(config, f)
