from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import tomli

from symph.config.profiles import apply_profile_overrides
from symph.config.settings import SymphConfig

CONFIG_FILE_NAME = "config.toml"


def _find_config_file(data_dir: Path) -> Path | None:
    env_path = os.environ.get("SYMPH_CONFIG")
    if env_path:
        p = Path(env_path).expanduser().resolve()
        if p.is_file():
            return p
    candidate = data_dir / CONFIG_FILE_NAME
    if candidate.is_file():
        return candidate
    return None


def _load_toml(path: Path) -> dict[str, Any]:
    with path.open("rb") as f:
        return tomli.load(f)


def _merge_config(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    result = base.copy()
    for key, value in overlay.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_config(result[key], value)
        else:
            result[key] = value
    return result


def load_config() -> SymphConfig:
    config = SymphConfig()

    profile_name = config.profile.name
    config = apply_profile_overrides(config, profile_name)

    data_dir = Path(config.data_dir).expanduser().resolve()
    config_file = _find_config_file(data_dir)
    if config_file is not None:
        file_overrides = _load_toml(config_file)
        merged = _merge_config(config.model_dump(), file_overrides)
        config = SymphConfig(**merged)

    return config
