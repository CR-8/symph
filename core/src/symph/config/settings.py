from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_DATA_DIR = Path.home() / ".symph"


class CorsConfig(BaseModel):
    allow_origins: list[str] = Field(default=["*"], description="Allowed CORS origins")
    allow_methods: list[str] = Field(default=["*"], description="Allowed CORS methods")
    allow_headers: list[str] = Field(default=["*"], description="Allowed CORS headers")


class RateLimitConfig(BaseModel):
    enabled: bool = Field(default=False, description="Enable rate limiting")
    max_requests: int = Field(default=100, ge=1, description="Max requests per window")
    window_seconds: int = Field(default=60, ge=1, description="Rate limit window in seconds")


class ServerConfig(BaseModel):
    host: str = Field(default="127.0.0.1", description="Bind address")
    port: int = Field(default=8000, ge=1, le=65535, description="Bind port")
    reload: bool = Field(default=False, description="Auto-reload on file changes")
    workers: int = Field(default=1, ge=1, le=64, description="Number of worker processes")


class DatabaseConfig(BaseModel):
    url: str = Field(
        default=f"sqlite+aiosqlite:///{DEFAULT_DATA_DIR}/symph.db",
        description="Database connection URL",
    )
    echo: bool = Field(default=False, description="Log SQL statements")
    pool_size: int = Field(default=5, ge=1, description="Connection pool size")
    max_overflow: int = Field(default=10, ge=0, description="Max overflow connections")


class AuthConfig(BaseModel):
    enabled: bool = Field(default=False, description="Enable authentication")
    jwt_secret: str = Field(default="change-me-in-production", description="JWT signing secret")
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=15, ge=1, description="Access token TTL")
    refresh_token_expire_days: int = Field(default=7, ge=1, description="Refresh token TTL")
    bcrypt_rounds: int = Field(default=12, ge=4, le=31, description="Bcrypt hash rounds")


class LoggingConfig(BaseModel):
    level: Literal["debug", "info", "warning", "error"] = Field(default="info")
    format: Literal["text", "json"] = Field(default="text")
    file: str | None = Field(default=None, description="Optional log file path")


class MonitoringConfig(BaseModel):
    enabled: bool = Field(default=False)
    prometheus: bool = Field(default=False)
    sentry_dsn: str | None = Field(default=None)


class StorageConfig(BaseModel):
    provider: Literal["local"] = Field(default="local")
    library_path: str = Field(default="~/media", description="Path to media library")
    temp_path: str = Field(default=f"{DEFAULT_DATA_DIR}/tmp", description="Temporary file path")
    primary_tier: str = Field(default="ssd", description="Primary write tier")
    ram_cache_size_mb: int = Field(default=1024, ge=0, description="RAM cache max size in MB")
    auto_migrate: bool = Field(default=False, description="Enable automatic tier migration")
    migration_schedule: str = Field(default="0 3 * * 0", description="Migration cron schedule (default: weekly Sun 3AM)")
    promote_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="Score threshold for promotion")
    demote_threshold: float = Field(default=0.3, ge=0.0, le=1.0, description="Score threshold for demotion")


class ProfileConfig(BaseModel):
    name: str = Field(default="personal", description="Active profile name")


class StreamingConfig(BaseModel):
    cache_dir: str = Field(default=f"{DEFAULT_DATA_DIR}/transcode_cache", description="Transcoding cache directory")
    max_concurrent_streams: int = Field(default=50, ge=1, description="Max simultaneous transcoding streams")
    ffmpeg_path: str = Field(default="ffmpeg", description="Path to FFmpeg binary")
    transcode_bitrate: str = Field(default="128k", description="Target bitrate for transcoding")
    enable_transcoding: bool = Field(default=True, description="Enable on-the-fly transcoding")
    default_target_format: str | None = Field(default=None, description="Default transcoding format (mp3, opus)")


class EventsConfig(BaseModel):
    history_size: int = Field(default=1000, ge=0, description="Max events kept in history for late joiners")


class WorkersConfig(BaseModel):
    backend: Literal["threadpool", "celery"] = Field(default="threadpool", description="Worker backend")
    concurrency: int = Field(default=4, ge=1, le=64, description="Worker concurrency")
    broker_url: str = Field(default="", description="Broker URL (for celery backend)")
    result_backend: str = Field(default="", description="Result backend URL (for celery backend)")


class PluginConfig(BaseModel):
    directory: str = Field(default=f"{DEFAULT_DATA_DIR}/plugins", description="Plugin installation directory")
    auto_enable: bool = Field(default=True, description="Auto-enable plugins after install")
    sandbox_enabled: bool = Field(default=False, description="Enable plugin sandbox isolation")


class SymphConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SYMPH_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    cors: CorsConfig = CorsConfig()
    rate_limit: RateLimitConfig = RateLimitConfig()
    server: ServerConfig = ServerConfig()
    database: DatabaseConfig = DatabaseConfig()
    auth: AuthConfig = AuthConfig()
    logging: LoggingConfig = LoggingConfig()
    monitoring: MonitoringConfig = MonitoringConfig()
    storage: StorageConfig = StorageConfig()
    streaming: StreamingConfig = StreamingConfig()
    events: EventsConfig = EventsConfig()
    workers: WorkersConfig = WorkersConfig()
    plugins: PluginConfig = PluginConfig()
    profile: ProfileConfig = ProfileConfig()
    data_dir: str = Field(default=str(DEFAULT_DATA_DIR), description="Data directory for Symph state")


def resolve_data_dir(cfg: SymphConfig) -> Path:
    p = Path(cfg.data_dir).expanduser().resolve()
    p.mkdir(parents=True, exist_ok=True)
    return p


def resolve_library_path(cfg: SymphConfig) -> Path:
    p = Path(cfg.storage.library_path).expanduser().resolve()
    return p


def resolve_database_url(cfg: SymphConfig) -> str:
    url = cfg.database.url
    data_dir = resolve_data_dir(cfg)
    url = url.replace("{data_dir}", str(data_dir))
    url = url.replace("~", str(Path.home()))
    url = os.path.expanduser(url)
    return url
