from __future__ import annotations

from typing import Any

from symph.config.settings import SymphConfig

ProfileOverrides = dict[str, dict[str, Any]]

PROFILES: dict[str, ProfileOverrides] = {
    "personal": {
        "server": {
            "host": "127.0.0.1",
            "port": 8000,
            "reload": False,
            "workers": 1,
            "cors_origins": ["*"],
        },
        "auth": {
            "enabled": False,
            "access_token_expire_minutes": 1440,
            "refresh_token_expire_days": 30,
        },
        "logging": {
            "level": "info",
            "format": "text",
        },
        "monitoring": {
            "enabled": False,
        },
    },
    "development": {
        "server": {
            "host": "127.0.0.1",
            "port": 8000,
            "reload": True,
            "workers": 1,
            "cors_origins": ["*"],
        },
        "auth": {
            "enabled": False,
            "access_token_expire_minutes": 1440,
        },
        "logging": {
            "level": "debug",
            "format": "text",
        },
        "monitoring": {
            "enabled": False,
        },
        "database": {
            "echo": True,
        },
    },
    "testing": {
        "server": {
            "host": "127.0.0.1",
            "port": 8000,
            "reload": False,
            "workers": 1,
            "cors_origins": ["*"],
        },
        "auth": {
            "enabled": False,
        },
        "logging": {
            "level": "debug",
            "format": "text",
        },
        "monitoring": {
            "enabled": False,
        },
    },
    "production": {
        "server": {
            "host": "0.0.0.0",
            "port": 8000,
            "reload": False,
            "workers": 4,
            "cors_origins": [],
            "rate_limit": "1000/hour",
        },
        "auth": {
            "enabled": True,
            "access_token_expire_minutes": 60,
            "refresh_token_expire_days": 7,
        },
        "logging": {
            "level": "warning",
            "format": "json",
        },
        "monitoring": {
            "enabled": True,
        },
    },
    "enterprise": {
        "server": {
            "host": "0.0.0.0",
            "port": 8000,
            "reload": False,
            "workers": 8,
            "cors_origins": [],
            "rate_limit": "5000/hour",
        },
        "auth": {
            "enabled": True,
            "access_token_expire_minutes": 30,
            "refresh_token_expire_days": 1,
        },
        "logging": {
            "level": "warning",
            "format": "json",
        },
        "monitoring": {
            "enabled": True,
            "prometheus": True,
        },
    },
}


def apply_profile_overrides(config: SymphConfig, profile_name: str) -> SymphConfig:
    overrides = PROFILES.get(profile_name)
    if overrides is None:
        return config

    current = config.model_dump()
    for section, values in overrides.items():
        if section in current and isinstance(current[section], dict):
            current[section].update(values)

    return SymphConfig(**current)
