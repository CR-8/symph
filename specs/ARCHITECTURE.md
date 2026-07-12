# Symph — Architecture Document

**Status:** Draft v2 (Revised)
**Last Updated:** 2026-07-12
**Review:** Incorporated all 15 review points. Event-driven. Core-only scope. MediaItem base. Intelligence Layer. Worker abstraction. Feature flags. Versioned APIs. Capability plugins. Tiered storage.

---

## 1. Architecture Philosophy

```
┌──────────────────────────────────────────────────────────┐
│                   Design Principles                       │
├──────────────────────────────────────────────────────────┤
│  • Modules communicate through events — never directly   │
│  • Core implements only: Gateway, Config, CLI, DB,       │
│    Media, Library, Streaming, Storage                    │
│  • Everything else is an interface or extension          │
│  • Plugins register Capabilities — core consumes them    │
│  • Workers are abstracted — never depend on Celery       │
│  • All media extends MediaItem — never design for music  │
│  • Feature flags gate experimental/incomplete features   │
│  • Configuration is profile-based, layered at runtime    │
│  • Storage is tiered (RAM → SSD → HDD → NAS → S3 → Cold)│
│  • Auth is optional — personal mode is first-class       │
│  • SQLite for beginners, PostgreSQL for scale            │
│  • CLI is primary interface, Docker is secondary         │
└──────────────────────────────────────────────────────────┘
```

---

## 2. High-Level Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        CLI (symph)                            │
│  init | start | doctor | config | library | storage          │
│  plugins | backup | restore | update | logs                  │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────▼───────────────────────────────────┐
│                     Gateway (FastAPI)                         │
│  FeatureFlags | AuthMiddleware | RateLimit | CORS | Logging  │
│  OpenAPI | WebSocket | SSE                                    │
└──────────────────────────┬───────────────────────────────────┘
                           │
              ┌────────────▼────────────┐
              │     Event Bus (core)    │
              │  pub/sub — all modules  │
              │  communicate via events │
              └────┬────┬────┬────┬────┘
                   │    │    │    │
         ┌─────────┘    │    │    └─────────┐
         ▼              ▼    ▼              ▼
   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
   │  Config  │  │  Media   │  │ Library  │  │ Storage  │
   │  Service │  │  Engine  │  │ Manager  │  │  Engine  │
   └──────────┘  └──────────┘  └──────────┘  └──────────┘
   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
   │ Streaming│  │   Auth   │  │  Search  │  │   Sync   │
   │  Engine  │  │  Service │  │  (basic) │  │(arch only)│
   └──────────┘  └──────────┘  └──────────┘  └──────────┘
                   │    │    │
              ┌────▼────▼────▼────┐
              │   Worker Queue     │
              │ (ITaskQueue abs.)  │
              │ Celery | Dramatiq  │
              │ ThreadPool | RQ    │
              └────────┬──────────┘
                       │
              ┌────────▼──────────┐
              │  Plugin Manager    │
              │ Capability-based   │
              └────────┬──────────┘
                       │
         ┌─────────────┼─────────────┐
         ▼             ▼             ▼
   ┌──────────┐  ┌──────────┐  ┌──────────┐
   │ Core     │  │Extensions│  │ Plugins  │
   │ (shipped)│  │(1st-party│  │(3rd-party│
   │          │  │ optional)│  │ community)│
   └──────────┘  └──────────┘  └──────────┘
```

### 2.1 Repository Split

```
symph/
├── core/          # WHAT SHIPS: Gateway, Config, CLI, DB, Media, Library, Streaming, Storage
│                  # Plus: interfaces for everything else
├── extensions/    # OFFICIAL FIRST-PARTY: MusicBrainz, Lyrics, S3, LastFM, AI Embeddings
│                  # Shipped separately, depend on core APIs only
├── plugins/       # THIRD-PARTY: Community-contributed, installed via CLI
└── apps/          # UI: Mobile (React Native), desktop (Tauri — future)
```

### 2.2 Core Modules (v1 — Implemented)

| Module | Responsibility | Status |
|--------|---------------|--------|
| **gateway** | FastAPI app, middleware, routing, OpenAPI | Implement |
| **config** | Profile-based layered configuration | Implement |
| **cli** | Command-line tool (Typer) | Implement |
| **database** | Engine factory (SQLite/Postgres), migrations | Implement |
| **media** | MediaItem model, file parsing, tag extraction | Implement |
| **library** | Library CRUD, scanning, organization | Implement |
| **streaming** | Audio streaming, transcoding, range requests | Implement |
| **storage** | Tiered storage abstraction, local FS provider | Implement |
| **auth** | Authentication (no-auth + JWT modes) | Implement |
| **search** | Basic full-text search (FTS5/tsvector) | Implement |

### 2.3 Core Modules (v1 — Interface Only)

| Module | Responsibility | What It Contains |
|--------|---------------|------------------|
| **intelligence** | AI interfaces: embeddings, LLMs, classification, feature extraction, agents, recommendations | Protocols + schemas only |
| **analytics** | Listening stats, reporting interfaces | Protocols + events only |
| **sync** | Cross-device state synchronization design | Architecture doc + interfaces |
| **metadata** | Metadata enrichment provider interface | IMetadataProvider protocol |
| **notifications** | Push, webhook notification interfaces | INotifier protocol |

---

## 3. Event-Driven Architecture

### 3.1 The Event Bus is the Central Nervous System

All modules communicate through the Event Bus. Direct module-to-module calls are forbidden.

```
┌──────────┐     ┌──────────┐     ┌──────────┐
│  Media   │────>│  Event   │<────│  Auth    │
│  Engine  │     │   Bus    │     │  Service │
└──────────┘     └────┬─────┘     └──────────┘
                      │
           ┌──────────┼──────────┐
           ▼          ▼          ▼
     ┌──────────┐ ┌──────────┐ ┌──────────┐
     │ Library  │ │ Storage  │ │Streaming │
     │ Manager  │ │  Engine  │ │  Engine  │
     └──────────┘ └──────────┘ └──────────┘
```

### 3.2 Event Catalog

```python
# ── Media Events ──────────────────────────────────
MediaItemScanned        # A media file was scanned from disk
MediaItemAdded          # A new item entered the library
MediaItemUpdated        # Metadata was updated
MediaItemRemoved        # An item was deleted from library
MediaItemPlayed         # Playback started for an item

# ── Library Events ────────────────────────────────
LibraryCreated          # A new library was configured
LibraryDeleted          # A library was removed
LibraryScanStarted      # Scan initiated on a library
LibraryScanProgress     # Scan progress update  
LibraryScanCompleted    # Scan finished {added, updated, removed}
LibraryScanFailed       # Scan encountered an error

# ── Playback Events ───────────────────────────────
PlaybackStarted         # User started playing an item
PlaybackPaused          # User paused playback
PlaybackResumed         # User resumed playback  
PlaybackStopped         # Playback ended
PlaybackSeeked          # User seeked to position
PlaybackProgress        # Periodic position update
QueueUpdated            # Play queue was modified

# ── Storage Events ────────────────────────────────
StorageProviderAdded    # New storage provider registered
StorageProviderRemoved  # Storage provider removed
StorageTierChanged      # Item moved between tiers
StorageMigrationStarted # Migration between providers
StorageMigrationCompleted
StorageMigrationFailed
CacheEvictionStarted    # Cache cleanup triggered
CacheItemEvicted        # Specific item evicted from cache

# ── Auth Events ───────────────────────────────────
UserLoggedIn
UserLoggedOut
UserCreated
UserDeleted
AuthenticationFailed
TokenRefreshed

# ── Plugin Events ─────────────────────────────────
PluginInstalled
PluginEnabled
PluginDisabled
PluginRemoved
PluginUpdated
PluginError

# ── System Events ─────────────────────────────────
ServerStarted
ServerStopping
ConfigurationChanged
FeatureFlagToggled
HealthCheckFailed
BackupCompleted
RestoreCompleted
```

### 3.3 Event Bus Interface

```python
class IEventBus(Protocol):
    """Central pub/sub event bus."""

    async def publish(self, event: SymphEvent) -> None: ...
    def subscribe(self, event_type: type[SymphEvent], handler: EventHandler) -> None: ...
    def unsubscribe(self, event_type: type[SymphEvent], handler: EventHandler) -> None: ...

class SymphEvent(BaseModel):
    id: UUID
    timestamp: datetime
    source: str          # module identifier
    type: str            # "MediaItemAdded", "PlaybackStarted", ...
    data: dict           # event-specific payload
    metadata: dict | None = None  # tracing, correlation, feature flags
```

### 3.4 Event-Driven Integration Example

```python
# Instead of:
class PlaybackService:
    def __init__(self, analytics_service: AnalyticsService):
        self.analytics = analytics_service  # DIRECT COUPLING — BAD

    async def start_playback(self, user_id: str, item_id: str):
        ...
        await self.analytics.track_play(user_id, item_id)

# Use:
class PlaybackService:
    def __init__(self, event_bus: IEventBus):
        self.event_bus = event_bus  # DECOUPLED

    async def start_playback(self, user_id: str, item_id: str):
        ...
        await self.event_bus.publish(SymphEvent(
            type="PlaybackStarted",
            source="streaming",
            data={"user_id": user_id, "item_id": item_id},
        ))
        # Analytics plugin subscribes to PlaybackStarted — zero coupling
```

---

## 4. MediaItem — Generic Base Entity

### 4.1 Class Hierarchy

```python
class MediaItem(Base):
    """Base entity for ALL media types. Never design around music."""

    __tablename__ = "media_items"

    id: UUID
    media_type: str          # "music.track", "podcast.episode", "video", "document", "image"
    title: str
    sort_title: str | None
    description: str | None
    duration: float | None   # seconds
    size: int                # bytes
    checksum: str            # SHA-256
    mime_type: str
    file_path: str
    storage_provider_id: str
    storage_tier: str        # "ram", "ssd", "hdd", "nas", "s3", "cold"
    library_id: UUID

    # Metadata (generic, type-specific in subclass)
    metadata: JSON           # Flexible metadata blob
    tags: list[str]          # Generic tags
    language: str | None
    date_added: datetime
    date_modified: datetime

    # Relations
    library: Library
    files: list[MediaFile]
    artwork: Artwork | None
    playbacks: list[PlaybackHistory]
    favorites: list[Favorite]
    ratings: list[Rating]

class Track(MediaItem):
    """Music-specific. media_type = 'music.track'"""

    __mapper_args__ = {"polymorphic_identity": "music.track"}

    track_number: int | None
    disc_number: int | None
    artist_id: UUID | None
    album_id: UUID | None
    genre_id: UUID | None
    year: int | None
    bitrate: int | None
    sample_rate: int | None
    isrc: str | None
    mb_track_id: str | None

    artist: Artist | None
    album: Album | None
    genre: Genre | None
    lyrics: list[Lyric]

class PodcastEpisode(MediaItem):
    """Podcast-specific. media_type = 'podcast.episode'"""

    __mapper_args__ = {"polymorphic_identity": "podcast.episode"}

    podcast_id: UUID
    episode_number: int | None
    season_number: int | None
    published_at: datetime | None
    duration: float
    explicit: bool = False

    podcast: Podcast
    transcript: Transcript | None

class VideoItem(MediaItem):
    """Video-specific. media_type = 'video'"""

    __mapper_args__ = {"polymorphic_identity": "video"}

    width: int | None
    height: int | None
    codec: str | None
    fps: float | None
    has_audio: bool = True
    subtitles: list[Subtitle]

class Document(MediaItem):
    """Document-specific. media_type = 'document'"""

    __mapper_args__ = {"polymorphic_identity": "document"}

    page_count: int | None
    author: str | None
    isbn: str | None

class ImageItem(MediaItem):
    """Image-specific. media_type = 'image'"""

    __mapper_args__ = {"polymorphic_identity": "image"}

    width: int
    height: int
    camera: str | None
    gps_lat: float | None
    gps_lon: float | None
    taken_at: datetime | None
```

### 4.2 Polymorphic API

```
GET /api/v1/items                    # All media items (paginated, filterable by media_type)
GET /api/v1/items/{id}               # Any media type
GET /api/v1/items/{id}/stream        # Stream any playable media
GET /api/v1/items/{id}/download      # Download any media
POST /api/v1/items/{id}/favorite     # Favorite any media

# Type-specific endpoints (opt-in, extensions)
GET /api/v1/artists                  # Music only — via extension
GET /api/v1/albums                   # Music only — via extension
GET /api/v1/podcasts                 # Podcasts — via extension
```

---

## 5. Intelligence Layer (Interface Only — v1)

### 5.1 Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                   Intelligence Layer (core)                   │
│  Pure interfaces + schemas. Zero implementations in core.    │
├──────────────────────────────────────────────────────────────┤
│  IEmbeddingProvider                                           │
│  IRecommendationProvider                                      │
│  IClassificationProvider                                      │
│  ILLMProvider                                                 │
│  IFeatureExtractionProvider                                   │
│  IAgentProvider                                               │
└──────────────────────────────────────────────────────────────┘
           ▲                          ▲
           │                          │
           │  (plugins implement)     │
           │                          │
┌──────────┴──────────┐   ┌──────────┴──────────┐
│  Extension:          │   │  Plugin:            │
│  AI Embeddings       │   │  OpenAI Provider    │
│  (sentence-transform)│   │  (external API)     │
└─────────────────────┘   └─────────────────────┘
```

### 5.2 Intelligence Interfaces

```python
class IEmbeddingProvider(Protocol):
    """Generate vector embeddings for media items and text."""

    provider_id: str
    vector_dimensions: int

    async def embed_text(self, texts: list[str]) -> list[list[float]]: ...
    async def embed_media_item(self, item: MediaItem) -> list[float]: ...

class IRecommendationProvider(Protocol):
    """Generate personalized recommendations."""

    provider_id: str

    async def recommend_for_user(
        self, user_id: str, limit: int = 20, context: RecommendationContext | None = None
    ) -> list[Recommendation]: ...

    async def similar_to_item(
        self, item_id: str, limit: int = 20
    ) -> list[Recommendation]: ...

class IClassificationProvider(Protocol):
    """Classify media items (genre, mood, era, language)."""

    provider_id: str

    async def classify(self, item: MediaItem) -> list[Classification]: ...
    async def batch_classify(self, items: list[MediaItem]) -> dict[str, list[Classification]]: ...

class ILLMProvider(Protocol):
    """Large language model access for natural language tasks."""

    provider_id: str

    async def complete(self, prompt: str, context: LLMContext | None = None) -> str: ...
    async def chat(self, messages: list[LLMMessage]) -> LLMResponse: ...

class IFeatureExtractionProvider(Protocol):
    """Extract features from media files (audio fingerprinting, OCR, etc.)."""

    provider_id: str

    async def extract_features(self, item: MediaItem) -> FeatureVector: ...

class IAgentProvider(Protocol):
    """Autonomous agents for complex media tasks."""

    provider_id: str

    async def run(self, task: AgentTask) -> AgentResult: ...
```

---

## 6. Worker Abstraction

### 6.1 Architecture

```python
class ITaskQueue(Protocol):
    """Abstract task queue — never depend on Celery directly."""

    async def enqueue(self, task: Task) -> TaskID: ...
    async def enqueue_with_delay(self, task: Task, delay: timedelta) -> TaskID: ...
    async def cancel(self, task_id: TaskID) -> None: ...
    async def get_status(self, task_id: TaskID) -> TaskStatus: ...

class IWorkerBackend(Protocol):
    """Abstract worker backend — Celery, Dramatiq, RQ, ThreadPool."""

    async def start(self) -> None: ...
    async def stop(self) -> None: ...
    def register_handler(self, task_type: str, handler: Callable) -> None: ...

class Task(BaseModel):
    id: UUID
    type: str                    # "scan.library", "transcode.file", "ai.embed"
    payload: dict
    priority: int = 5
    max_retries: int = 3
    timeout: int = 300
    scheduled_at: datetime | None = None
    feature_flag: str | None = None  # Gate behind feature flag
```

### 6.2 Backend Implementations

```python
class CeleryBackend(IWorkerBackend):
    """Production backend using Celery + Redis/RabbitMQ."""

    def __init__(self, broker_url: str, result_backend: str): ...

class DramatiqBackend(IWorkerBackend):
    """Alternative production backend using Dramatiq + Redis."""

    def __init__(self, broker_url: str): ...

class ThreadPoolBackend(IWorkerBackend):
    """Fallback for personal deployments. No external dependencies."""

    def __init__(self, max_workers: int = 4): ...

class RQBackend(IWorkerBackend):
    """Lightweight option using RQ + Redis."""

    def __init__(self, connection: Redis): ...
```

### 6.3 Worker Configuration

```toml
[workers]
backend = "threadpool"  # threadpool | celery | dramatiq | rq
concurrency = 4

# Only used when backend = "celery" | "dramatiq" | "rq"
[workers.broker]
url = ""  # empty = use threadpool fallback

[workers.queues]
high = { concurrency = 2 }
default = { concurrency = 2 }
low = { concurrency = 1 }

[workers.feature_flags]
# Gate specific task types behind feature flags
ai_embedding = "ai"
semantic_search = "experimental_search"
```

---

## 7. Feature Flags

### 7.1 Flag Catalog

```python
class FeatureFlag(str, Enum):
    # Core (always available)
    AUTH = "auth"                    # Authentication system
    SEARCH_FULLTEXT = "search_fulltext"  # Basic full-text search

    # Gated (opt-in)
    AI = "ai"                        # All AI features
    ANALYTICS = "analytics"          # Listening statistics
    SEARCH_SEMANTIC = "search_semantic"  # Vector/semantic search
    SEARCH_FUZZY = "search_fuzzy"    # Fuzzy/typo-tolerant search
    PLUGIN_MARKETPLACE = "plugin_marketplace"  # Plugin registry
    DOWNLOADER = "downloader"        # Offline download
    WRAPPED = "wrapped"              # Yearly wrapped
    SYNC = "sync"                    # Cross-device sync
    WEBHOOKS = "webhooks"            # Outgoing webhooks
    PUBLIC_API = "public_api"        # External API access
```

### 7.2 Feature Flag System

```python
class FeatureFlagService:
    """Central feature flag evaluator."""

    def __init__(self, config: FeatureFlagConfig, event_bus: IEventBus):
        self._config = config
        self._event_bus = event_bus

    def is_enabled(self, flag: FeatureFlag, context: FlagContext | None = None) -> bool:
        """Evaluate whether a feature is enabled.

        Priority:
        1. Runtime override (context.user, context.request)
        2. Environment variable (SYMPH_FEATURE_AI=true)
        3. Configuration file (symph.toml [features] section)
        4. Default (all off except core flags)
        """
        ...

    async def set_enabled(self, flag: FeatureFlag, enabled: bool) -> None:
        """Toggle a feature flag at runtime."""
        self._config.set_override(flag, enabled)
        await self._event_bus.publish(SymphEvent(
            type="FeatureFlagToggled",
            source="config",
            data={"flag": flag.value, "enabled": enabled},
        ))
```

### 7.3 Using Feature Flags in Code

```python
@app.get("/api/v1/search/semantic")
async def semantic_search(
    query: str,
    flags: FeatureFlagService = Depends(get_feature_flags),
):
    if not flags.is_enabled(FeatureFlag.SEARCH_SEMANTIC):
        raise HTTPException(status_code=404, detail="Not available")

    # Gate worker tasks
    if flags.is_enabled(FeatureFlag.AI):
        await task_queue.enqueue(Task(
            type="ai.embed",
            payload={"item_id": item_id},
            feature_flag="ai",  # Worker checks this
        ))
```

---

## 8. Versioned Public APIs

### 8.1 API Catalog

| API | Version | Stability | Description |
|-----|---------|-----------|-------------|
| **HTTP API** | `v1` | Stable | REST + WebSocket + SSE |
| **Plugin API** | `v1` | Stable | Plugin capability registration |
| **Storage API** | `v1` | Stable | `IStorageProvider` protocol |
| **Auth API** | `v1` | Stable | `IAuthProvider` protocol |
| **Streaming API** | `v1` | Stable | `IStreamingProvider` protocol |
| **Metadata API** | `v1` | Experimental | `IMetadataProvider` protocol |
| **AI API** | `v1` | Experimental | Intelligence layer protocols |
| **CLI API** | `v1` | Stable | CLI plugin commands |
| **SDK API** | `v1` | Stable | Python SDK client |
| **Event API** | `v1` | Stable | Event type contracts |

### 8.2 API Versioning Strategy

```
# HTTP API
/api/v1/items

# Plugin API — imported from core.plugins.api.v1
from symph.plugins.api.v1 import IStorageProvider, CapabilityManifest

# SDK — versioned package
pip install symph-sdk==1.*  # Compatible with server v1.x

# Events — versioned schema
class MediaItemAddedV1(SymphEvent):
    type: Literal["MediaItemAdded"] = "MediaItemAdded"
    data: MediaItemAddedDataV1

# Deprecation policy
# - Major version: breaking changes
# - Minor version: additive, backward-compatible
# - Deprecation: annotated in OpenAPI + logged, removed after 2 minors
```

### 8.3 Semantic Versioning for APIs

```python
# API version = {major}.{minor}
# Plugin declares which API version it targets
class PluginManifest(BaseModel):
    id: str
    version: str  # Plugin's own version (semver)
    api_version: str  # "1.0" — which Plugin API version

    @property
    def major_api(self) -> int:
        return int(self.api_version.split(".")[0])

# Core rejects plugins targeting an incompatible major API version
```

---

## 9. Configuration System

### 9.1 Priority Order

```
1. Runtime (API calls, feature flag overrides)
2. Environment Variables (SYMPH_*)
3. Profile File (symph.{profile}.toml)
4. Base Config File (symph.toml)
5. Defaults
```

### 9.2 Profiles

```toml
# symph.toml (base — shared across profiles)
[server]
host = "0.0.0.0"
port = 8000

[database]
url = "sqlite:///data/symph.db"

# symph.development.toml
[server]
log_level = "debug"
reload = true

# symph.production.toml
[server]
log_level = "info"
workers = 4

[database]
url = "postgresql://..."
pool_size = 20

# symph.personal.toml
[auth]
mode = "none"

[workers]
backend = "threadpool"

# symph.enterprise.toml
[auth]
mode = "required"
oidc_discovery_url = "https://..."
ldap_url = "ldap://..."

[workers]
backend = "celery"

[monitoring]
enabled = true
```

### 9.3 Configuration Loading

```python
class ConfigLoader:
    """Loads configuration with layered priority."""

    def load(self, profile: str | None = None) -> SymphConfig:
        # 1. Defaults
        config = self._load_defaults()

        # 2. Base config file
        if Path("symph.toml").exists():
            self._merge(config, self._load_file("symph.toml"))

        # 3. Profile config file
        profile = profile or os.getenv("SYMPH_PROFILE", "personal")
        profile_file = f"symph.{profile}.toml"
        if Path(profile_file).exists():
            self._merge(config, self._load_file(profile_file))

        # 4. Environment variables
        self._merge_env(config)

        # 5. Return (runtime overrides applied via API)
        return config
```

---

## 10. Tiered Storage Architecture

### 10.1 Storage Tiers

```
┌────────────────────────────────────────────┐
│             StorageService                   │
│  Reads from best available tier             │
│  Writes to primary tier                     │
│  Migration policies move between tiers      │
├────────────────────────────────────────────┤
│                                             │
│  ┌────────────────────────────────────┐     │
│  │  Tier 0: RAM Cache                 │     │
│  │  • In-memory LRU                   │     │
│  │  • Size: configurable (1GB def.)   │     │
│  │  • Eviction: scoring engine        │     │
│  └──────────────┬─────────────────────┘     │
│                 ▼                           │
│  ┌────────────────────────────────────┐     │
│  │  Tier 1: Local SSD                 │     │
│  │  • Primary write target            │     │
│  │  • Hot content, recent additions   │     │
│  │  • Provider: local filesystem      │     │
│  └──────────────┬─────────────────────┘     │
│                 ▼                           │
│  ┌────────────────────────────────────┐     │
│  │  Tier 2: Local HDD                 │     │
│  │  • Bulk storage                    │     │
│  │  • Older/less-accessed content     │     │
│  │  • Provider: local filesystem      │     │
│  └──────────────┬─────────────────────┘     │
│                 ▼                           │
│  ┌────────────────────────────────────┐     │
│  │  Tier 3: NAS / Network Attached    │     │
│  │  • SMB / NFS mount                 │     │
│  │  • Shared family library           │     │
│  └──────────────┬─────────────────────┘     │
│                 ▼                           │
│  ┌────────────────────────────────────┐     │
│  │  Tier 4: S3 / Object Storage       │     │
│  │  • MinIO / R2 / B2 / AWS S3        │     │
│  │  • Scalable, cheap storage         │     │
│  └──────────────┬─────────────────────┘     │
│                 ▼                           │
│  ┌────────────────────────────────────┐     │
│  │  Tier 5: Cold / Archive            │     │
│  │  • Glacier, Deep Archive           │     │
│  │  • Rarely accessed content         │     │
│  │  • Long retrieval times            │     │
│  └────────────────────────────────────┘     │
└──────────────────────────────────────────────┘
```

### 10.2 Intelligent Tier Migration

```python
class TierMigrationPolicy(BaseModel):
    """Defines when content moves between tiers."""

    promote: PromotionRule | None = None  # Cold → S3 → NAS → HDD → SSD
    demote: DemotionRule | None = None    # SSD → HDD → NAS → S3 → Cold

    # Rules are evaluated periodically by the migration worker
    # Score = f(recency, frequency, importance, size, tier_cost_delta)

class PromotionRule(BaseModel):
    min_score: float         # Promote if score exceeds threshold
    max_access_latency: int  # Promote if current tier too slow
    target_tier: str         # Promote to

class DemotionRule(BaseModel):
    max_score: float         # Demote if score below threshold
    min_last_accessed_days: int  # Demote if untouched for N days
    target_tier: str         # Demote to
```

---

## 11. Plugin Capability System

### 11.1 Capability Model

```python
class Capability(str, Enum):
    """Registered capabilities a plugin can provide."""

    STORAGE = "storage"              # IStorageProvider
    AUTHENTICATION = "auth"          # IAuthProvider
    METADATA = "metadata"            # IMetadataProvider
    STREAMING = "streaming"          # IStreamingProvider
    AI_EMBEDDING = "ai.embedding"    # IEmbeddingProvider
    AI_RECOMMENDATION = "ai.recommendation"  # IRecommendationProvider
    AI_CLASSIFICATION = "ai.classification"  # IClassificationProvider
    AI_LLM = "ai.llm"               # ILLMProvider
    AI_FEATURE_EXTRACTION = "ai.feature_extraction"  # IFeatureExtractionProvider
    AI_AGENT = "ai.agent"           # IAgentProvider
    IMPORT = "import"               # IImporter
    EXPORT = "export"               # IExporter
    VISUALIZATION = "visualization"  # Chart/dashboard widgets
    NOTIFICATION = "notification"    # INotifier
    THEME = "theme"                 # UI theme provider
    SEARCH = "search"               # ISearchBackend
    ANALYTICS = "analytics"         # IAnalyticsProvider
    SYNC = "sync"                   # ISyncProvider
    CLI_COMMAND = "cli.command"      # Additional CLI commands
    WEBHOOK = "webhook"             # IWebhookHandler
    EVENT_HANDLER = "event.handler"  # Event subscribers
```

### 11.2 Capability Registration

```python
class CapabilityRegistration(BaseModel):
    """What a plugin registers with the core."""

    plugin_id: str
    capabilities: set[Capability]

    # Provider instances (one per capability)
    providers: dict[Capability, Any]

    # Event handlers
    event_handlers: list[EventHandlerRegistration]

    # CLI commands
    cli_commands: list[CLICommand]

    # Routes (FastAPI routers)
    routes: list[Route]

    # Web UI extensions
    ui_extensions: list[UIExtension]

class PluginManager:
    """Manages plugin lifecycle via capabilities."""

    def get_provider(self, capability: Capability) -> Any | None:
        """Get the first provider registered for a capability."""
        ...

    def get_all_providers(self, capability: Capability) -> list[Any]:
        """Get all providers for a capability."""
        ...

    async def load_plugin(self, manifest: PluginManifest) -> None:
        """Discover capabilities, register providers, subscribe events."""
        ...
```

---

## 12. Sync Engine (Architecture Only)

### 12.1 Design

```python
class ISyncProvider(Protocol):
    """Synchronize state across devices."""

    provider_id: str

    async def push(self, user_id: str, device_id: str, state: SyncState) -> SyncResult: ...
    async def pull(self, user_id: str, device_id: str, since: datetime) -> SyncState: ...
    async def resolve_conflicts(self, local: SyncState, remote: SyncState) -> SyncState: ...

@dataclass
class SyncState:
    """State that can be synced across devices."""

    play_queue: QueueState | None
    favorites: list[FavoriteState] | None
    playlists: list[PlaylistState] | None
    playback_progress: dict[str, PlaybackProgress] | None  # item_id → position
    history: list[PlaybackRecord] | None
    settings: dict[str, Any] | None
```

---

## 13. Configuration Schema (Revised)

```toml
[server]
host = "0.0.0.0"
port = 8000
log_level = "info"
secret_key = ""  # auto-generated if empty
profile = "personal"  # personal | development | testing | production | enterprise

[database]
url = "sqlite:///data/symph.db"
pool_size = 10
echo = false

[cache]
url = ""  # empty = in-memory fallback
ttl_default = 300

[features]
# Core — always on
auth = true
search_fulltext = true

# Gated — opt-in
ai = false
analytics = false
search_semantic = false
search_fuzzy = true
plugin_marketplace = false
downloader = false
wrapped = false
sync = false
webhooks = false
public_api = false

[storage]
provider = "local"
root = "/data/media"

[storage.tiers]
primary = "ssd"       # Where new content lands
# Tier-specific configs
[storage.tiers.ssd]
path = "/var/symph/data"
max_size = "100GB"

[storage.tiers.hdd]
path = "/mnt/storage"
max_size = "2TB"

[storage.tiers.s3]
endpoint = ""
bucket = ""
region = ""
access_key = ""
secret_key = ""

[storage.policies]
default_mode = "unlimited"
cleanup_threshold = 0.9

[storage.migration]
auto_migrate = false
schedule = "0 3 * * 0"  # Weekly at 3 AM Sunday

[auth]
mode = "optional"  # none | optional | required
jwt_secret = ""
jwt_expiry = 604800
session_expiry = 2592000

[library]
scan_interval = 300
watch_filesystem = true
parallel_scans = 2

[workers]
backend = "threadpool"  # threadpool | celery | dramatiq | rq
concurrency = 4

[plugins]
directory = "/data/plugins"
auto_enable = true
allow_unsigned = false

[cli]
colors = true
interactive = true
```
