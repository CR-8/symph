from __future__ import annotations

from pathlib import Path
from typing import Any

from symph.config_file_manager import ConfigFileManager

_config_manager = ConfigFileManager()


CONFIG_FILE_NAME = _config_manager.CONFIG_FILE_NAME


def get_config_path() -> Path:
    return _config_manager.get_config_path()


def read_config() -> dict[str, Any]:
    return _config_manager.read_config()


def write_config(config: dict[str, Any]) -> None:
    _config_manager.write_config(config)
