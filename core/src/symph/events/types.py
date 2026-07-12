from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# ── Event Categories ─────────────────────────────────
EVENT_CATEGORIES = {
    "media": "Media Events",
    "library": "Library Events",
    "playback": "Playback Events",
    "storage": "Storage Events",
    "auth": "Auth Events",
    "plugin": "Plugin Events",
    "system": "System Events",
}

# ── Event Type Constants ─────────────────────────────
class _EventTypes:
    # Media
    MediaItemScanned = "MediaItemScanned"
    MediaItemAdded = "MediaItemAdded"
    MediaItemUpdated = "MediaItemUpdated"
    MediaItemRemoved = "MediaItemRemoved"
    MediaItemPlayed = "MediaItemPlayed"

    # Library
    LibraryCreated = "LibraryCreated"
    LibraryDeleted = "LibraryDeleted"
    LibraryScanStarted = "LibraryScanStarted"
    LibraryScanProgress = "LibraryScanProgress"
    LibraryScanCompleted = "LibraryScanCompleted"
    LibraryScanFailed = "LibraryScanFailed"

    # Playback
    PlaybackStarted = "PlaybackStarted"
    PlaybackPaused = "PlaybackPaused"
    PlaybackResumed = "PlaybackResumed"
    PlaybackStopped = "PlaybackStopped"
    PlaybackSeeked = "PlaybackSeeked"
    PlaybackProgress = "PlaybackProgress"
    QueueUpdated = "QueueUpdated"

    # Storage
    StorageProviderAdded = "StorageProviderAdded"
    StorageProviderRemoved = "StorageProviderRemoved"
    StorageTierChanged = "StorageTierChanged"
    StorageMigrationStarted = "StorageMigrationStarted"
    StorageMigrationCompleted = "StorageMigrationCompleted"
    StorageMigrationFailed = "StorageMigrationFailed"
    CacheEvictionStarted = "CacheEvictionStarted"
    CacheItemEvicted = "CacheItemEvicted"

    # Auth
    UserLoggedIn = "UserLoggedIn"
    UserLoggedOut = "UserLoggedOut"
    UserCreated = "UserCreated"
    UserDeleted = "UserDeleted"
    AuthenticationFailed = "AuthenticationFailed"
    TokenRefreshed = "TokenRefreshed"

    # Plugin
    PluginInstalled = "PluginInstalled"
    PluginEnabled = "PluginEnabled"
    PluginDisabled = "PluginDisabled"
    PluginRemoved = "PluginRemoved"
    PluginUpdated = "PluginUpdated"
    PluginError = "PluginError"

    # System
    ServerStarted = "ServerStarted"
    ServerStopping = "ServerStopping"
    ConfigurationChanged = "ConfigurationChanged"
    FeatureFlagToggled = "FeatureFlagToggled"
    HealthCheckFailed = "HealthCheckFailed"
    BackupCompleted = "BackupCompleted"
    RestoreCompleted = "RestoreCompleted"


EVENT_TYPES = _EventTypes()

# ── Event Category Mapping ──────────────────────────
EVENT_CATEGORY_MAP: dict[str, str] = {
    EVENT_TYPES.MediaItemScanned: "media",
    EVENT_TYPES.MediaItemAdded: "media",
    EVENT_TYPES.MediaItemUpdated: "media",
    EVENT_TYPES.MediaItemRemoved: "media",
    EVENT_TYPES.MediaItemPlayed: "media",
    EVENT_TYPES.LibraryCreated: "library",
    EVENT_TYPES.LibraryDeleted: "library",
    EVENT_TYPES.LibraryScanStarted: "library",
    EVENT_TYPES.LibraryScanProgress: "library",
    EVENT_TYPES.LibraryScanCompleted: "library",
    EVENT_TYPES.LibraryScanFailed: "library",
    EVENT_TYPES.PlaybackStarted: "playback",
    EVENT_TYPES.PlaybackPaused: "playback",
    EVENT_TYPES.PlaybackResumed: "playback",
    EVENT_TYPES.PlaybackStopped: "playback",
    EVENT_TYPES.PlaybackSeeked: "playback",
    EVENT_TYPES.PlaybackProgress: "playback",
    EVENT_TYPES.QueueUpdated: "playback",
    EVENT_TYPES.StorageProviderAdded: "storage",
    EVENT_TYPES.StorageProviderRemoved: "storage",
    EVENT_TYPES.StorageTierChanged: "storage",
    EVENT_TYPES.StorageMigrationStarted: "storage",
    EVENT_TYPES.StorageMigrationCompleted: "storage",
    EVENT_TYPES.StorageMigrationFailed: "storage",
    EVENT_TYPES.CacheEvictionStarted: "storage",
    EVENT_TYPES.CacheItemEvicted: "storage",
    EVENT_TYPES.UserLoggedIn: "auth",
    EVENT_TYPES.UserLoggedOut: "auth",
    EVENT_TYPES.UserCreated: "auth",
    EVENT_TYPES.UserDeleted: "auth",
    EVENT_TYPES.AuthenticationFailed: "auth",
    EVENT_TYPES.TokenRefreshed: "auth",
    EVENT_TYPES.PluginInstalled: "plugin",
    EVENT_TYPES.PluginEnabled: "plugin",
    EVENT_TYPES.PluginDisabled: "plugin",
    EVENT_TYPES.PluginRemoved: "plugin",
    EVENT_TYPES.PluginUpdated: "plugin",
    EVENT_TYPES.PluginError: "plugin",
    EVENT_TYPES.ServerStarted: "system",
    EVENT_TYPES.ServerStopping: "system",
    EVENT_TYPES.ConfigurationChanged: "system",
    EVENT_TYPES.FeatureFlagToggled: "system",
    EVENT_TYPES.HealthCheckFailed: "system",
    EVENT_TYPES.BackupCompleted: "system",
    EVENT_TYPES.RestoreCompleted: "system",
}

# ── Base Event Model ─────────────────────────────────
class SymphEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str
    type: str
    data: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] | None = None


EventHandler = Callable[[SymphEvent], Awaitable[None]]


# ── Convenience Constructor ─────────────────────────
def event(
    event_type: str,
    source: str,
    data: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> SymphEvent:
    return SymphEvent(
        type=event_type,
        source=source,
        data=data or {},
        metadata=metadata,
    )


# ── Re-export type constants as module-level names ──
MediaItemScanned = EVENT_TYPES.MediaItemScanned
MediaItemAdded = EVENT_TYPES.MediaItemAdded
MediaItemUpdated = EVENT_TYPES.MediaItemUpdated
MediaItemRemoved = EVENT_TYPES.MediaItemRemoved
MediaItemPlayed = EVENT_TYPES.MediaItemPlayed
LibraryCreated = EVENT_TYPES.LibraryCreated
LibraryDeleted = EVENT_TYPES.LibraryDeleted
LibraryScanStarted = EVENT_TYPES.LibraryScanStarted
LibraryScanProgress = EVENT_TYPES.LibraryScanProgress
LibraryScanCompleted = EVENT_TYPES.LibraryScanCompleted
LibraryScanFailed = EVENT_TYPES.LibraryScanFailed
PlaybackStarted = EVENT_TYPES.PlaybackStarted
PlaybackPaused = EVENT_TYPES.PlaybackPaused
PlaybackResumed = EVENT_TYPES.PlaybackResumed
PlaybackStopped = EVENT_TYPES.PlaybackStopped
PlaybackSeeked = EVENT_TYPES.PlaybackSeeked
PlaybackProgress = EVENT_TYPES.PlaybackProgress
QueueUpdated = EVENT_TYPES.QueueUpdated
StorageProviderAdded = EVENT_TYPES.StorageProviderAdded
StorageProviderRemoved = EVENT_TYPES.StorageProviderRemoved
StorageTierChanged = EVENT_TYPES.StorageTierChanged
StorageMigrationStarted = EVENT_TYPES.StorageMigrationStarted
StorageMigrationCompleted = EVENT_TYPES.StorageMigrationCompleted
StorageMigrationFailed = EVENT_TYPES.StorageMigrationFailed
CacheEvictionStarted = EVENT_TYPES.CacheEvictionStarted
CacheItemEvicted = EVENT_TYPES.CacheItemEvicted
UserLoggedIn = EVENT_TYPES.UserLoggedIn
UserLoggedOut = EVENT_TYPES.UserLoggedOut
UserCreated = EVENT_TYPES.UserCreated
UserDeleted = EVENT_TYPES.UserDeleted
AuthenticationFailed = EVENT_TYPES.AuthenticationFailed
TokenRefreshed = EVENT_TYPES.TokenRefreshed
PluginInstalled = EVENT_TYPES.PluginInstalled
PluginEnabled = EVENT_TYPES.PluginEnabled
PluginDisabled = EVENT_TYPES.PluginDisabled
PluginRemoved = EVENT_TYPES.PluginRemoved
PluginUpdated = EVENT_TYPES.PluginUpdated
PluginError = EVENT_TYPES.PluginError
ServerStarted = EVENT_TYPES.ServerStarted
ServerStopping = EVENT_TYPES.ServerStopping
ConfigurationChanged = EVENT_TYPES.ConfigurationChanged
FeatureFlagToggled = EVENT_TYPES.FeatureFlagToggled
HealthCheckFailed = EVENT_TYPES.HealthCheckFailed
BackupCompleted = EVENT_TYPES.BackupCompleted
RestoreCompleted = EVENT_TYPES.RestoreCompleted
