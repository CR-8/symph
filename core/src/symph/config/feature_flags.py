from __future__ import annotations

import os
from collections.abc import MutableMapping


FLAG_ENV_PREFIX = "SYMPH_FLAG_"


class FeatureFlagService:
    def __init__(self, flags: dict[str, bool] | None = None) -> None:
        self._flags: dict[str, bool] = {}
        if flags:
            self._flags.update(flags)
        self._load_env_overrides()

    def _load_env_overrides(self) -> None:
        for key, value in os.environ.items():
            if key.startswith(FLAG_ENV_PREFIX):
                flag_name = key[len(FLAG_ENV_PREFIX) :].lower()
                self._flags[flag_name] = value.lower() in ("1", "true", "yes", "on")

    def is_enabled(self, flag: str) -> bool:
        return self._flags.get(flag, False)

    def enable(self, flag: str) -> None:
        self._flags[flag] = True

    def disable(self, flag: str) -> None:
        self._flags[flag] = False

    def set(self, flag: str, value: bool) -> None:
        self._flags[flag] = value

    def all(self) -> MutableMapping[str, bool]:
        return dict(self._flags)

    def reset(self, flags: dict[str, bool] | None = None) -> None:
        self._flags.clear()
        if flags:
            self._flags.update(flags)
        self._load_env_overrides()


_default_flags: dict[str, bool] = {
    "library_auto_scan": False,
    "experimental_streaming": False,
    "plugin_sandbox": False,
    "metrics_collection": False,
    "telemetry": False,
}

flags = FeatureFlagService(_default_flags)
