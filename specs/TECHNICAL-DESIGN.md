# Symph — Technical Design Document

**Status:** Draft v2 (Revised)
**Covers:** Plugin Capability System, Tiered Storage Engine, MediaItem Scanner, Worker Abstraction, Intelligence Layer, Sync Engine

---

## 1. Plugin Capability System

### 1.1 Capability Model

```python
class Capability(str, Enum):
    """Plugin capability identifiers."""

    # Core capabilities
    STORAGE = "storage"
    AUTHENTICATION = "auth"
    METADATA = "metadata"
    STREAMING = "streaming"
    SEARCH = "search"

    # Intelligence capabilities
    AI_EMBEDDING = "ai.embedding"
    AI_RECOMMENDATION = "ai.recommendation"
    AI_CLASSIFICATION = "ai.classification"
    AI_LLM = "ai.llm"
    AI_FEATURE_EXTRACTION = "ai.feature_extraction"
    AI_AGENT = "ai.agent"

    # Data capabilities
    IMPORT = "import"
    EXPORT = "export"
    SYNC = "sync"

    # UI capabilities
    VISUALIZATION = "visualization"
    THEME = "theme"
    NOTIFICATION = "notification"

    # Platform capabilities
    ANALYTICS = "analytics"
    CLI_COMMAND = "cli.command"
    WEBHOOK = "webhook"
    EVENT_HANDLER = "event.handler"
```

### 1.2 Plugin Manifest

```json
{
  "id": "symph-ext-storage-s3",
  "name": "S3 Storage Provider",
  "version": "1.0.0",
  "api_version": "1.0",
  "symph_version": ">=1.0.0 <2.0.0",
  "description": "Amazon S3 and S3-compatible storage backend",
  "author": "Symph Team",
  "license": "MIT",
  "entry": "symph_ext_storage_s3/plugin.py",
  "capabilities": ["storage"],
  "config_schema": {
    "type": "object",
    "properties": {
      "endpoint": { "type": "string" },
      "region": { "type": "string" },
      "bucket": { "type": "string", "description": "S3 bucket name" },
      "access_key_id": { "type": "string" },
      "secret_access_key": { "type": "string" },
      "path_style": { "type": "boolean", "default": false }
    },
    "required": ["endpoint", "bucket"]
  },
  "permissions": ["network:outbound"],
  "events_subscribed": ["StorageTierChanged"],
  "events_emitted": ["StorageMigrationProgress"]
}
```

### 1.3 Capability Registration Flow

```python
class PluginManager:
    """
    Capability-based plugin lifecycle.

    Flow:
    1. discover() — scan plugin directories for manifest.json
    2. validate() — check api_version compatibility, dependency resolution
    3. load() — import plugin entry point module
    4. register() — call plugin.register_capabilities(registry)
    5. enable() — set active, subscribe events, start workers
    6. disable() — unsubscribe events, stop workers, persist state
    """

    def __init__(self, event_bus: IEventBus, feature_flags: FeatureFlagService):
        self._registry = CapabilityRegistry()
        self._event_bus = event_bus
        self._feature_flags = feature_flags
        self._loaded: dict[str, PluginInstance] = {}

    async def load_plugin(self, manifest_path: Path) -> PluginManifest:
        manifest = PluginManifest.from_file(manifest_path)

        # Check API compatibility
        if Version(manifest.api_version).major != API_VERSION.major:
            raise IncompatibleAPIError(
                f"Plugin requires API v{manifest.api_version}, "
                f"core provides API v{API_VERSION}"
            )

        # Check feature flag
        if manifest.required_feature_flag:
            if not self._feature_flags.is_enabled(manifest.required_feature_flag):
                self._logger.warning(
                    "Plugin %s requires feature flag %s which is disabled",
                    manifest.id, manifest.required_feature_flag,
                )
                manifest.state = PluginState.DISABLED
                return manifest

        # Load entry point
        spec = importlib.util.spec_from_file_location(
            manifest.id, manifest.entry_path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Register capabilities
        plugin_instance = module.register_capabilities(CapabilityRegistry())
        self._registry.register(manifest.id, plugin_instance)
        self._loaded[manifest.id] = plugin_instance

        # Subscribe to events
        for event_type in plugin_instance.subscribed_events:
            handler = plugin_instance.get_event_handler(event_type)
            self._event_bus.subscribe(event_type, handler)

        manifest.state = PluginState.ENABLED
        await self._event_bus.publish(SymphEvent(
            type="PluginEnabled",
            source="plugin_manager",
            data={"plugin_id": manifest.id, "capabilities": list(manifest.capabilities)},
        ))
        return manifest

    def get_provider(self, capability: Capability) -> Any | None:
        """Get first registered provider for a capability."""
        return self._registry.get_first(capability)

    def get_all_providers(self, capability: Capability) -> list[Any]:
        """Get all registered providers for a capability."""
        return self._registry.get_all(capability)
```

### 1.4 Plugin Sandbox

```python
class PluginSandbox:
    """
    Plugins run in subprocess with capability-based restrictions.

    Each capability declares its required permissions:
    - storage: filesystem read/write to {plugin_data_dir}
    - network:outbound (s3, api calls): allowed hosts/ports
    - metadata: read-only access to core database
    - ai: GPU access if available
    """

    CAPABILITY_PERMISSIONS: dict[Capability, set[Permission]] = {
        Capability.STORAGE: {
            Permission(name="filesystem_read", paths=["{data_dir}"]),
            Permission(name="filesystem_write", paths=["{plugin_data_dir}"]),
            Permission(name="network_outbound", ports=[443, 80]),
        },
        Capability.AI_EMBEDDING: {
            Permission(name="memory", limit_mb=1024),
            Permission(name="cpu", limit_cores=2),
            Permission(name="gpu", optional=True),
        },
        Capability.METADATA: {
            Permission(name="network_outbound", hosts=["*"], ports=[443]),
            Permission(name="database_read", tables=["media_items", "artists", "albums"]),
        },
    }

    async def run_safe(
        self, plugin_id: str, fn_name: str, args: dict, timeout: int = 30
    ) -> Any:
        permissions = self._resolve_permissions(plugin_id)
        ...
```

---

## 2. Tiered Storage Engine

### 2.1 Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    StorageService                         │
│                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │  Tier Router │  │  Migration   │  │  Scoring Engine│  │
│  │  (best tier) │  │  Scheduler   │  │  (promote/     │  │
│  │              │  │              │  │   demote)      │  │
│  └──────┬───────┘  └──────┬───────┘  └───────┬────────┘  │
│         │                 │                  │          │
│         └─────────────────┼──────────────────┘          │
│                           │                              │
│              ┌────────────▼────────────┐                 │
│              │    TierProviderPool      │                 │
│              │  Routes: tier → provider │                 │
│              └───┬────┬────┬────┬──────┘                 │
│                  │    │    │    │                        │
│         ┌────────┘    │    │    └────────┐              │
│         ▼             ▼    ▼             ▼              │
│   ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│   │  RAM     │ │  SSD     │ │  HDD     │ │  S3      │  │
│   │  Cache   │ │  (local) │ │  (local) │ │  (MinIO/ │  │
│   │          │ │          │ │          │ │  R2/B2)  │  │
│   └──────────┘ └──────────┘ └──────────┘ └──────────┘  │
│   ┌──────────┐                                           │
│   │  NAS     │  ┌──────────┐                             │
│   │  (SMB/   │  │  Cold    │                             │
│   │  NFS)    │  │  Archive │                             │
│   └──────────┘  └──────────┘                             │
└──────────────────────────────────────────────────────────┘
```

### 2.2 Tier Configuration

```python
@dataclass
class StorageTier:
    id: str                           # "ram", "ssd", "hdd", "nas", "s3", "cold"
    label: str                        # "RAM Cache", "Local SSD", ...
    priority: int                     # 0=fastest, 5=slowest
    provider: IStorageProvider
    max_size: int | None              # bytes, None=unlimited
    cost_per_gb: float                # for migration decisions
    read_latency_ms: float            # for scoring
    write_latency_ms: float
    is_cache: bool = False            # RAM cache: ephemeral
    requires_network: bool = False    # S3, NAS, Cold

@dataclass
class TierPolicy:
    """Rules for when content should move between tiers."""

    promote: PromoteRule | None = None
    demote: DemoteRule | None = None

@dataclass
class PromoteRule:
    description: str
    condition: Callable[[ScoredItem, StorageTier], bool]
    target_tier: str
    schedule: str | None = None  # cron expression, None=immediate

@dataclass
class DemoteRule:
    description: str
    condition: Callable[[ScoredItem, StorageTier], bool]
    target_tier: str
    schedule: str | None = None
```

### 2.3 Tier Selection

```python
class TierRouter:
    """
    Routes read/write operations to the best tier.

    Write: always to primary tier (configurable, default: ssd)
    Read: from the highest-priority tier that has the content

    Cache hierarchy:
    1. RAM (hot) — LRU, ephemeral
    2. SSD (warm) — recent/frequent content
    3. HDD (bulk) — older content
    4. NAS (shared) — family library
    5. S3 (scalable) — large archives
    6. Cold (archive) — rarely accessed
    """

    async def read(self, item: MediaItem) -> AsyncIterator[bytes]:
        # Check RAM cache
        if cached := await self._ram_cache.get(item.id):
            return self._iter_bytes(cached)

        # Check SSD
        if await self._tiers["ssd"].provider.exists(item):
            self._promote_if_needed(item, "ssd", self._tiers["ram"])
            return self._tiers["ssd"].provider.read(item)

        # Check HDD
        if await self._tiers["hdd"].provider.exists(item):
            self._promote_if_needed(item, "hdd", self._tiers["ssd"])
            return self._tiers["hdd"].provider.read(item)

        # Check NAS
        if await self._tiers["nas"].provider.exists(item):
            return self._tiers["nas"].provider.read(item)

        # Check S3
        if await self._tiers["s3"].provider.exists(item):
            self._promote_if_needed(item, "s3", self._tiers["nas"])
            return self._tiers["s3"].provider.read(item)

        # Fallback to cold archive
        return self._tiers["cold"].provider.read(item)
```

### 2.4 Scoring Engine for Tier Migration

```python
@dataclass
class ScoredItem:
    item_id: str
    size: int
    current_tier: str

    # Scoring factors
    last_accessed: datetime
    access_count: int
    days_since_last_access: float
    is_favorite: bool
    rating: float | None
    days_since_added: float
    is_pinned: bool

    @property
    def score(self) -> float:
        """
        Composite score for tier placement decisions.

        Higher score = more valuable = should be on faster tier.

        w1 = 0.35 — Recency (last accessed)
        w2 = 0.25 — Frequency (total plays)
        w3 = 0.20 — Importance (favorites, ratings)
        w4 = 0.10 — Freshness (recently added)
        w5 = 0.10 — Pin bonus (user-pinned items)

        Score range: 0.0 - 1.0
        """
        if self.is_pinned:
            return 1.0  # Pinned items always stay on fastest tier

        recency = 1.0 / (self.days_since_last_access + 1.0)
        frequency = min(self.access_count / 100, 1.0)
        importance = 0.5 + (0.5 * (self.rating or 0) / 5)
        if self.is_favorite:
            importance = min(importance + 0.3, 1.0)
        freshness = 1.0 / (self.days_since_added + 1.0)
        pin_bonus = 0.0

        return (
            0.35 * recency
            + 0.25 * frequency
            + 0.20 * importance
            + 0.10 * freshness
            + 0.10 * pin_bonus
        )

class TierMigrationScheduler:
    """Evaluates migration policies on a schedule."""

    PROMOTE_THRESHOLD = 0.7   # Score > 0.7 → promote to faster tier
    DEMOTE_THRESHOLD = 0.3    # Score < 0.3 → demote to slower tier

    async def evaluate_migrations(self, tier: StorageTier) -> list[MigrationAction]:
        items = await self._get_items_on_tier(tier.id)
        scored = [ScoredItem.from_item(item) for item in items]

        actions = []
        for s in scored:
            score = s.score

            if score > self.PROMOTE_THRESHOLD:
                # Find the next faster non-cache tier
                target = self._find_target_tier(tier.id, direction="up")
                if target and target.priority < tier.priority:
                    actions.append(MigrationAction(
                        item_id=s.item_id,
                        source_tier=tier.id,
                        target_tier=target.id,
                        reason=f"Promote: score={score:.2f} > {self.PROMOTE_THRESHOLD}",
                    ))

            elif score < self.DEMOTE_THRESHOLD and not s.is_pinned:
                target = self._find_target_tier(tier.id, direction="down")
                if target and target.priority > tier.priority:
                    actions.append(MigrationAction(
                        item_id=s.item_id,
                        source_tier=tier.id,
                        target_tier=target.id,
                        reason=f"Demote: score={score:.2f} < {self.DEMOTE_THRESHOLD}",
                    ))

        return actions
```

---

## 3. MediaItem Scanner (Generic)

### 3.1 Scanner Pipeline

```
User triggers scan  OR  Filesystem watcher detects change
         │
         ▼
┌──────────────────────────────────────────┐
│  Phase 1: Walk & Classify                │
│  • Recursively walk library directory    │
│  • Detect MIME type (filetype library)   │
│  • Compare with DB (checksum lookup)     │
│  • Classify: new | updated | unchanged   │
│  • Route to type-specific parser         │
│    (audio, video, document, image)       │
└────────────────┬─────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│  Phase 2: Parse & Extract                │
│  • Parse tags based on media type:       │
│    - Audio: Mutagen (ID3, Vorbis, etc.) │
│    - Video: FFmpeg probe                │
│    - Document: python-magic, exiftool   │
│    - Image: Pillow, exiftool            │
│  • Extract embedded artwork/thumbnails   │
│  • Calculate checksum (xxhash3 + SHA256) │
│  • Build MediaItem base fields            │
└────────────────┬─────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│  Phase 3: Match & Merge                  │
│  • Match to existing records (by         │
│    checksum, external ID)                │
│  • Merge metadata (prefer embedded,      │
│    enrich from external sources)         │
│  • Handle multi-file media (albums,      │
│    discs, episodes)                      │
└────────────────┬─────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│  Phase 4: Persist                        │
│  • Bulk upsert in transaction            │
│  • Update search index (FTS5/tsvector)   │
│  • Store artwork to cache tier           │
│  • Publish MediaItemScanned event         │
└─────────────────────────────────────────┘
```

### 3.2 Type-Specific Parsing

```python
class MediaParser:
    """Generic media parser that delegates to type-specific handlers."""

    def __init__(self):
        self._handlers: dict[str, TypeHandler] = {
            "audio/mpeg": AudioHandler(),
            "audio/flac": AudioHandler(),
            "audio/ogg": AudioHandler(),
            "audio/mp4": AudioHandler(),
            "audio/x-m4a": AudioHandler(),
            "audio/wav": AudioHandler(),
            "video/mp4": VideoHandler(),
            "video/x-matroska": VideoHandler(),
            "video/webm": VideoHandler(),
            "image/jpeg": ImageHandler(),
            "image/png": ImageHandler(),
            "image/webp": ImageHandler(),
            "application/pdf": DocumentHandler(),
            "application/epub+zip": DocumentHandler(),
        }

    async def parse(self, path: Path, mime_type: str) -> ParsedMedia:
        handler = self._handlers.get(mime_type)
        if not handler:
            raise UnsupportedMediaType(f"No handler for {mime_type}")
        return await handler.parse(path)

class AudioHandler(TypeHandler):
    """Handles all audio formats via Mutagen + FFmpeg fallback."""

    TAG_MAP = {
        "title": ["title", "titel"],
        "artist": ["artist", "artist_sort"],
        "album": ["album", "album_sort"],
        "album_artist": ["albumartist", "album_artist"],
        "genre": ["genre"],
        "year": ["date", "year", "originaldate"],
        "track_number": ["tracknumber", "track"],
        "disc_number": ["discnumber", "disc"],
        "total_tracks": ["totaltracks"],
        "composer": ["composer"],
        "bpm": ["bpm"],
        "isrc": ["isrc"],
        "mb_track_id": ["musicbrainz_trackid"],
        "mb_album_id": ["musicbrainz_albumid"],
        "mb_artist_id": ["musicbrainz_artistid"],
        "grouping": ["grouping"],
        "lyrics": ["lyrics", "unsyncedlyrics"],
        "label": ["organization", "label"],
        "catalognum": ["catalognumber"],
    }

    async def parse(self, path: Path) -> ParsedMedia:
        mutagen_file = await self._open_async(path)
        tags = self._extract_tags(mutagen_file)
        tech = self._extract_technical(mutagen_file)
        artwork = self._extract_artwork(mutagen_file)

        return ParsedMedia(
            media_type="music.track",
            title=tags.get("title", path.stem),
            duration=tech.get("duration"),
            size=path.stat().st_size,
            mime_type=self._detect_mime(path),
            bitrate=tech.get("bitrate"),
            sample_rate=tech.get("sample_rate"),
            track_number=tags.get("track_number"),
            disc_number=tags.get("disc_number"),
            artist=tags.get("artist"),
            album=tags.get("album"),
            genre=tags.get("genre"),
            year=int(tags["year"]) if tags.get("year") else None,
            isrc=tags.get("isrc"),
            mb_track_id=tags.get("mb_track_id"),
            mb_album_id=tags.get("mb_album_id"),
            mb_artist_id=tags.get("mb_artist_id"),
            artwork=artwork,
        )
```

### 3.3 Checksum Strategy

```python
class ContentHasher:
    """
    Two-tier hashing:
    - Fast (xxhash3_64): duplicate detection during scan
    - Full (SHA-256): integrity verification

    Storage layout:
    {library_id}/{media_type}/{xxhash[:2]}/{xxhash[2:4]}/{xxhash}{ext}
    """

    @staticmethod
    def fast_hash(path: Path) -> str:
        """xxhash3_64 of first 64KB + last 64KB + file size."""
        size = path.stat().st_size
        if size <= 131072:
            return xxhash3_64(path.read_bytes()).hexdigest()
        with open(path, "rb") as f:
            head = f.read(65536)
            f.seek(-65536, os.SEEK_END)
            tail = f.read(65536)
        return xxhash3_64(head + tail + str(size).encode()).hexdigest()

    @staticmethod
    async def full_hash(path: Path) -> str:
        h = hashlib.sha256()
        async with aiofiles.open(path, "rb") as f:
            while chunk := await f.read(8192):
                h.update(chunk)
        return h.hexdigest()
```

---

## 4. Worker Abstraction

### 4.1 Interface

```python
class ITaskQueue(Protocol):
    """Abstract task queue. Never depend on Celery directly."""

    async def enqueue(
        self,
        task: Task,
        queue: str = "default",
        delay: timedelta | None = None,
    ) -> str:
        """Submit a task for execution. Returns task ID."""
        ...

    async def enqueue_batch(
        self,
        tasks: list[Task],
        queue: str = "default",
    ) -> list[str]:
        """Submit multiple tasks. Returns task IDs."""
        ...

    async def cancel(self, task_id: str) -> bool:
        """Cancel a pending task."""
        ...

    async def get_status(self, task_id: str) -> TaskStatus:
        """Get current task status."""
        ...

    async def get_result(self, task_id: str, timeout: int = 30) -> Any:
        """Get task result, waiting if still running."""
        ...

class IWorkerBackend(Protocol):
    """Abstract worker execution backend."""

    async def start(self, concurrency: int = 4) -> None: ...
    async def stop(self, graceful: bool = True) -> None: ...
    def register_handler(self, task_type: str, handler: TaskHandler) -> None: ...

class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid7()))
    type: str                          # "scan.library", "transcode.file"
    payload: dict                      # Task-specific data
    priority: int = 5                  # 0=highest, 10=lowest
    queue: str = "default"             # "high", "default", "low"
    max_retries: int = 3
    retry_delay: int = 60              # seconds between retries
    timeout: int = 300                 # max execution time
    scheduled_at: datetime | None = None
    feature_flag: str | None = None    # Worker checks before executing
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

### 4.2 Backend Implementations

```python
class ThreadPoolBackend(IWorkerBackend):
    """Fallback for personal deployments. Zero external deps."""

    def __init__(self, max_workers: int = 4):
        self._pool = ThreadPoolExecutor(max_workers=max_workers)
        self._handlers: dict[str, TaskHandler] = {}
        self._running = False

    async def start(self, concurrency: int = 4) -> None:
        self._running = True
        self._logger.info("ThreadPool backend started (workers=%d)", concurrency)

    async def stop(self, graceful: bool = True) -> None:
        self._running = False
        if graceful:
            self._pool.shutdown(wait=True)
        else:
            self._pool.shutdown(wait=False)

    def register_handler(self, task_type: str, handler: TaskHandler) -> None:
        self._handlers[task_type] = handler

    async def execute(self, task: Task) -> Any:
        handler = self._handlers.get(task.type)
        if not handler:
            raise UnknownTaskError(f"No handler for {task.type}")

        if task.feature_flag and not feature_flags.is_enabled(task.feature_flag):
            self._logger.debug("Skipping task %s: feature %s disabled",
                               task.id, task.feature_flag)
            return None

        return await asyncio.get_event_loop().run_in_executor(
            self._pool, handler, task
        )

class CeleryBackend(IWorkerBackend):
    """Production backend using Celery."""

    def __init__(self, broker_url: str, result_backend: str):
        self._app = Celery(
            "symph",
            broker=broker_url,
            backend=result_backend,
        )
        self._handlers: dict[str, TaskHandler] = {}

    def register_handler(self, task_type: str, handler: TaskHandler) -> None:
        @self._app.task(name=task_type, bind=True, max_retries=3)
        def celery_task(self, payload: dict):
            if task.feature_flag and not feature_flags.is_enabled(task.feature_flag):
                return None
            return handler(Task(type=task_type, payload=payload))
        self._handlers[task_type] = celery_task
```

### 4.3 Task Routing

```python
class TaskRouter:
    """
    Routes tasks to appropriate queues based on type and priority.

    Queue mapping:
    - "high":   scan.library, import, backup
    - "default": transcode, convert, metadata.enrich
    - "low":     cache.cleanup, ai.embed (if feature-flagged)
    """

    QUEUE_MAP: dict[int, str] = {
        0: "high",
        1: "high",
        2: "high",
        3: "high",
        4: "high",
        5: "default",
        6: "default",
        7: "default",
        8: "low",
        9: "low",
        10: "low",
    }

    TASK_TYPE_QUEUE: dict[str, str] = {
        "scan.library": "high",
        "scan.file": "high",
        "import.file": "high",
        "transcode.file": "default",
        "metadata.enrich": "default",
        "cache.cleanup": "low",
        "ai.embed": "low",
        "storage.migrate": "low",
    }

    def get_queue(self, task: Task) -> str:
        return self.TASK_TYPE_QUEUE.get(task.type, "default")
```

---

## 5. Intelligence Layer (Interface Only)

### 5.1 Purpose

The Intelligence Layer defines **protocols for AI/ML capabilities**. Core ships zero AI implementations. Every capability is provided by a plugin or extension.

### 5.2 Interface Catalog

```python
class IEmbeddingProvider(Protocol):
    """Generate vector embeddings for media items and text."""

    provider_id: str
    vector_dimensions: int

    async def embed_text(self, texts: list[str]) -> list[list[float]]: ...
    async def embed_media_item(self, item: MediaItem) -> list[float]: ...
    async def embed_batch(self, items: list[MediaItem]) -> dict[str, list[float]]: ...

class IRecommendationProvider(Protocol):
    """Generate personalized recommendations."""

    provider_id: str

    async def recommend(
        self, user_id: str, limit: int = 20, context: RecContext | None = None
    ) -> list[Recommendation]: ...

    async def similar(
        self, item_id: str, limit: int = 20
    ) -> list[Recommendation]: ...

class IClassificationProvider(Protocol):
    """Classify media (genre, mood, era, language, explicit content)."""

    provider_id: str

    async def classify(self, item: MediaItem) -> list[Classification]: ...
    async def batch_classify(self, items: list[MediaItem]) -> dict[str, list[Classification]]: ...

class ILLMProvider(Protocol):
    """Access to large language models."""

    provider_id: str

    async def complete(self, prompt: str, context: LLMContext | None = None) -> str: ...
    async def chat(self, messages: list[Message]) -> Message: ...
    async def structured(self, prompt: str, output_schema: type[BaseModel]) -> BaseModel: ...

class IFeatureExtractionProvider(Protocol):
    """Extract features from media files."""

    provider_id: str

    async def extract(self, item: MediaItem) -> FeatureVector: ...
    async def fingerprint_audio(self, path: str) -> AudioFingerprint: ...
    async def extract_text(self, path: str) -> str: ...

class IAgentProvider(Protocol):
    """Execute autonomous agent tasks."""

    provider_id: str

    async def run(self, task: AgentTask) -> AgentResult: ...
```

### 5.3 Integration with Event Bus

```python
# Intelligence plugin subscribes to events:
class AIEmbeddingPlugin:
    subscribed_events = ["MediaItemAdded", "MediaItemUpdated"]

    async def on_media_item_added(self, event: SymphEvent):
        if not feature_flags.is_enabled(FeatureFlag.AI):
            return
        item = await self._media_service.get(event.data["item_id"])
        embedding = await self._provider.embed_media_item(item)
        await self._vector_store.upsert(item.id, embedding)

    async def on_media_item_updated(self, event: SymphEvent):
        if not feature_flags.is_enabled(FeatureFlag.AI):
            return
        item = await self._media_service.get(event.data["item_id"])
        # Only regenerate if metadata changed
        if event.data.get("metadata_changed"):
            embedding = await self._provider.embed_media_item(item)
            await self._vector_store.upsert(item.id, embedding)
```

---

## 6. Sync Engine (Architecture Only)

### 6.1 Design

```python
class ISyncProvider(Protocol):
    """
    Synchronize state across devices.

    Strategy:
    - Each device has a unique device_id
    - State is partitioned by user_id
    - Conflicts use last-writer-wins with timestamp
    - Full sync on connect, incremental sync via event log
    """

    provider_id: str

    async def push(self, user_id: str, device_id: str, state: SyncState) -> SyncResult: ...
    async def pull(self, user_id: str, device_id: str, since: datetime | None) -> SyncState: ...
    async def resolve(self, local: SyncState, remote: SyncState) -> SyncState: ...

@dataclass
class SyncState:
    play_queue: QueueState | None
    favorites: list[FavoriteEntry] | None
    playlists: list[PlaylistEntry] | None
    progress: dict[str, PlaybackPosition]  # item_id → position
    history: list[PlaybackRecord] | None
    settings: dict[str, Any] | None
    device_id: str
    timestamp: datetime

@dataclass
class SyncResult:
    success: bool
    pushed: int
    pulled: int
    conflicts: list[ConflictResolution]
    error: str | None = None
```

---

## 7. Versioned API Contracts

### 7.1 HTTP API

```python
# ApiVersion middleware
@app.middleware("http")
async def api_version_middleware(request: Request, call_next):
    # Read Accept-Version or URL prefix
    # /api/v1/... → version 1
    # Map to response headers
    response = await call_next(request)
    response.headers["X-API-Version"] = "1"
    response.headers["X-API-Deprecated"] = "true"  # if applicable
    return response

# Deprecation policy
# - Add Deprecated header + Warning header 2 minor versions before removal
# - Log warning in server metrics
# - Remove after 2 minor versions notice
```

### 7.2 Plugin API

```python
# core/plugins/api/v1/ — this is the PLUGIN API contract
# Breaking changes require a new major version
# Backward-compatible additions within same major version

API_VERSION = Version("1.0")

# Plugin discovers what API version core supports
# Core rejects manifest with api_version.major != API_VERSION.major
```

### 7.3 Event Schema Versioning

```python
# Events use semantic versioning in their type field
# MediaItemAdded → MediaItemAddedV1, MediaItemAddedV2

class MediaItemAddedV1(SymphEvent):
    type: str = "MediaItemAddedV1"
    data: MediaItemAddedDataV1

class MediaItemAddedV2(SymphEvent):
    type: str = "MediaItemAddedV2"
    data: MediaItemAddedDataV2
    # Extends V1 with additional fields
```

---

## 8. Error Handling

```python
class SymphError(Exception):
    """Base exception for all Symph errors."""

    code: str
    message: str
    status_code: int = 500
    details: dict | None = None

class NotFoundError(SymphError):
    status_code = 404

class ConflictError(SymphError):
    status_code = 409

class ValidationError(SymphError):
    status_code = 422

class AuthError(SymphError):
    status_code = 401

class StorageError(SymphError):
    status_code = 500

class FeatureDisabledError(SymphError):
    status_code = 404
    message = "This feature is not available"

# Error code conventions
# {module}_{error_type}
# "media_item_not_found"
# "library_scan_in_progress"
# "storage_provider_unavailable"
# "plugin_not_found"
# "tier_migration_failed"
# "worker_backend_not_available"
# "feature_disabled"
```
