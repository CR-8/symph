# Symph — Repository Structure

**Status:** Draft v2 (Revised)
**Notice:** Core/Extensions/Plugins split. Single-responsibility packages. No cruft.

---

## 1. Repository Topology

```
symph/
├── core/               # Ships with every install. No external dependencies.
├── extensions/         # Official first-party. Shipped separately. Uses core APIs only.
├── plugins/            # Third-party community. Installed via CLI.
├── apps/               # End-user applications (mobile, desktop).
├── sdk/                # Client SDK for external developers.
├── packages/           # Shared build configs and type definitions.
├── docs/               # Documentation and specifications.
├── scripts/            # Build, CI, and release scripts.
├── .github/            # GitHub workflows and templates.
└── specs/              # Architecture and design specifications.
```

---

## 2. Directory Structure

```
symph/
├── core/                                # ── CORE (ships with symph install) ──
│   ├── src/symph/
│   │   ├── __init__.py
│   │   ├── app.py                       # Application factory
│   │   │
│   │   ├── gateway/                     # FastAPI server
│   │   │   ├── __init__.py
│   │   │   ├── app.py                   # FastAPI app creation
│   │   │   ├── middleware/
│   │   │   │   ├── auth.py              # Authentication middleware
│   │   │   │   ├── cors.py              # CORS middleware
│   │   │   │   ├── rate_limit.py        # Rate limiting
│   │   │   │   └── logging.py           # Request logging
│   │   │   ├── routes/
│   │   │   │   ├── items.py             # /api/v1/items (media CRUD)
│   │   │   │   ├── library.py           # /api/v1/library
│   │   │   │   ├── playlists.py         # /api/v1/playlists
│   │   │   │   ├── search.py            # /api/v1/search
│   │   │   │   ├── playback.py          # /api/v1/playback
│   │   │   │   ├── auth.py              # /api/v1/auth
│   │   │   │   ├── storage.py           # /api/v1/storage
│   │   │   │   ├── health.py            # /api/v1/admin
│   │   │   │   ├── plugins.py           # /api/v1/plugins
│   │   │   │   └── events.py            # WS /events
│   │   │   ├── dependencies.py          # FastAPI dependency injection
│   │   │   └── errors.py                # Error handlers, SymphError
│   │   │
│   │   ├── modules/                     # Business logic modules
│   │   │   ├── config/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── loader.py            # Layered config loader
│   │   │   │   ├── settings.py          # Pydantic settings models
│   │   │   │   ├── defaults.py          # Default values
│   │   │   │   ├── profiles.py          # Profile handling
│   │   │   │   └── features.py          # Feature flag service
│   │   │   │
│   │   │   ├── media/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── scanner.py           # Filesystem scanner
│   │   │   │   ├── parser.py            # Tag/metadata parser
│   │   │   │   ├── hasher.py            # Content hashing
│   │   │   │   ├── watcher.py           # Filesystem watcher
│   │   │   │   └── artwork.py           # Artwork extractor
│   │   │   │
│   │   │   ├── library/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── service.py           # Library CRUD
│   │   │   │   └── scanner.py           # Orchestrates scan flow
│   │   │   │
│   │   │   ├── streaming/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── service.py           # Streaming orchestration
│   │   │   │   ├── transcoder.py        # FFmpeg transcoding
│   │   │   │   └── range.py             # Range request handling
│   │   │   │
│   │   │   ├── storage/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── service.py           # Storage operations
│   │   │   │   ├── cache.py             # Multi-tier cache
│   │   │   │   ├── scoring.py           # Cache scoring engine
│   │   │   │   ├── migration.py         # Tier migration
│   │   │   │   ├── providers/
│   │   │   │   │   ├── local.py         # Local filesystem
│   │   │   │   │   └── memory.py        # In-memory (cache)
│   │   │   │   └── policies.py          # Storage policies
│   │   │   │
│   │   │   ├── auth/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── service.py           # Auth orchestration
│   │   │   │   ├── jwt.py               # JWT token handling
│   │   │   │   └── password.py          # Password hashing
│   │   │   │
│   │   │   ├── search/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── service.py           # Search orchestration
│   │   │   │   └── backends/
│   │   │   │       ├── fts5.py          # SQLite FTS5
│   │   │   │       └── tsvector.py      # PostgreSQL tsvector
│   │   │   │
│   │   │   ├── events/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── bus.py               # Event bus implementation
│   │   │   │   └── types.py             # Event type definitions
│   │   │   │
│   │   │   ├── plugins/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── manager.py           # Plugin lifecycle
│   │   │   │   ├── registry.py          # Capability registry
│   │   │   │   ├── loader.py            # Plugin discovery
│   │   │   │   ├── sandbox.py           # Plugin sandbox
│   │   │   │   ├── api/
│   │   │   │   │   └── v1/             # Plugin API v1
│   │   │   │   │       ├── __init__.py
│   │   │   │   │       ├── capabilities.py  # Capability enum
│   │   │   │   │       ├── storage.py      # IStorageProvider
│   │   │   │   │       ├── auth.py         # IAuthProvider
│   │   │   │   │       ├── metadata.py     # IMetadataProvider
│   │   │   │   │       ├── streaming.py    # IStreamingProvider
│   │   │   │   │       ├── intelligence.py # Intelligence interfaces
│   │   │   │   │       ├── search.py       # ISearchBackend
│   │   │   │   │       ├── analytics.py    # IAnalyticsProvider
│   │   │   │   │       ├── sync.py         # ISyncProvider
│   │   │   │   │       ├── notifications.py # INotifier
│   │   │   │   │       └── cli.py          # CLICommand
│   │   │   │   └── manifest.py         # Plugin manifest model
│   │   │   │
│   │   │   ├── workers/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── interfaces.py        # ITaskQueue, IWorkerBackend
│   │   │   │   ├── backends/
│   │   │   │   │   ├── threadpool.py    # In-process fallback
│   │   │   │   │   └── celery.py        # Celery backend
│   │   │   │   └── tasks.py             # Built-in task definitions
│   │   │   │
│   │   │   └── sync/                    # ARCHITECTURE ONLY — interfaces
│   │   │       ├── __init__.py
│   │   │       └── interfaces.py        # ISyncProvider protocol
│   │   │
│   │   ├── models/                      # SQLAlchemy ORM models
│   │   │   ├── __init__.py
│   │   │   ├── base.py                  # Declarative base, mixins
│   │   │   ├── media_item.py            # MediaItem (base entity)
│   │   │   ├── track.py                 # Track (music) extends MediaItem
│   │   │   ├── album.py                 # Album (music grouping)
│   │   │   ├── artist.py                # Artist
│   │   │   ├── genre.py                 # Genre
│   │   │   ├── library.py               # Library
│   │   │   ├── playlist.py              # Playlist + PlaylistItem
│   │   │   ├── user.py                  # User
│   │   │   ├── favorite.py              # Polymorphic favorites
│   │   │   ├── rating.py                # Polymorphic ratings
│   │   │   ├── history.py               # PlaybackHistory
│   │   │   ├── artwork.py               # Artwork (polymorphic)
│   │   │   ├── media_file.py            # MediaFile (file storage record)
│   │   │   └── plugin.py                # Plugin persistence
│   │   │
│   │   ├── database/                    # Database infrastructure
│   │   │   ├── __init__.py
│   │   │   ├── engine.py                # Engine factory (SQLite/Postgres)
│   │   │   ├── session.py               # Session management
│   │   │   ├── migrations/
│   │   │   │   ├── env.py
│   │   │   │   ├── alembic.ini
│   │   │   │   └── versions/
│   │   │   └── utils.py
│   │   │
│   │   └── utils/                       # Shared utilities
│   │       ├── crypto.py
│   │       ├── logging.py
│   │       ├── pagination.py
│   │       └── file_utils.py
│   │
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   ├── conftest.py
│   │   └── factories.py
│   │
│   ├── pyproject.toml
│   ├── Dockerfile
│   └── Dockerfile.worker
│
├── extensions/                          # ── FIRST-PARTY EXTENSIONS ──
│   ├── storage-s3/
│   │   ├── src/symph_ext_storage_s3/
│   │   ├── manifest.json
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── metadata-musicbrainz/
│   │   ├── src/symph_ext_metadata_musicbrainz/
│   │   ├── manifest.json
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── ai-embeddings-local/
│   │   ├── src/symph_ext_ai_embeddings_local/
│   │   ├── manifest.json
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── scrobbler-lastfm/
│   │   ├── src/symph_ext_scrobbler_lastfm/
│   │   ├── manifest.json
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   └── lyrics-provider/
│       ├── src/symph_ext_lyrics/
│       ├── manifest.json
│       ├── tests/
│       └── pyproject.toml
│
├── plugins/                             # ── THIRD-PARTY PLUGINS ──
│   └── .gitkeep                         # (user-installed, not in repo)
│
├── apps/                                # ── END-USER APPLICATIONS ──
│   ├── mobile/                          # React Native / Expo
│   │   ├── app/                         # Expo Router pages
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── stores/                      # Zustand
│   │   ├── api/                         # TanStack Query client
│   │   ├── types/
│   │   ├── utils/
│   │   └── app.json
│   │
│   └── desktop/                         # Tauri (future — skeleton only)
│       └── src-tauri/
│
├── sdk/                                 # ── CLIENT SDK ──
│   ├── symph_sdk/
│   │   ├── __init__.py
│   │   ├── client.py                    # HTTP client
│   │   ├── async_client.py              # Async HTTP client
│   │   ├── models.py                    # Data models
│   │   └── errors.py                    # Error types
│   ├── tests/
│   ├── pyproject.toml
│   └── README.md
│
├── cli/                                 # ── CLI TOOL ──
│   ├── symph/
│   │   ├── __init__.py
│   │   ├── main.py                      # Typer app
│   │   ├── commands/
│   │   │   ├── init.py                  # Interactive setup
│   │   │   ├── start.py                 # Start server
│   │   │   ├── stop.py                  # Stop server
│   │   │   ├── status.py                # Server status
│   │   │   ├── doctor.py                # Diagnostics
│   │   │   ├── config.py                # Config get/set
│   │   │   ├── library.py               # Library management
│   │   │   ├── storage.py               # Storage management
│   │   │   ├── plugins.py               # Plugin lifecycle
│   │   │   ├── user.py                  # User management
│   │   │   ├── backup.py                # Backup/restore
│   │   │   ├── update.py                # Self-update
│   │   │   └── logs.py                  # Log tailing
│   │   └── utils/
│   │       ├── config.py
│   │       ├── process.py
│   │       └── display.py
│   ├── tests/
│   ├── pyproject.toml
│   └── README.md
│
├── packages/                            # ── SHARED PACKAGES ──
│   └── shared-types/                    # TypeScript types (API contract)
│       ├── src/index.ts
│       ├── package.json
│       └── tsconfig.json
│
├── docs/                                # ── DOCUMENTATION ──
│   ├── index.md
│   ├── getting-started.md
│   ├── architecture.md
│   ├── deployment/
│   ├── plugins/
│   │   ├── development.md
│   │   └── api-reference.md
│   ├── api/
│   ├── cli/
│   ├── contributing.md
│   └── roadmap.md
│
├── specs/                               # ── DESIGN SPECIFICATIONS ──
│   ├── INDEX.md
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── REPOSITORY.md
│   ├── TECHNICAL-DESIGN.md
│   ├── ROADMAP.md
│   └── ADR/                             # Architecture Decision Records
│       ├── INDEX.md
│       ├── 001-use-python-fastapi.md
│       ├── 002-use-react-native-expo.md
│       ├── 003-core-extensions-plugins.md
│       ├── 004-event-driven-architecture.md
│       ├── 005-media-item-base-entity.md
│       ├── 006-intelligence-layer-interfaces.md
│       ├── 007-worker-abstraction.md
│       ├── 008-feature-flags.md
│       ├── 009-tiered-storage.md
│       ├── 010-plugin-capability-system.md
│       ├── 011-versioned-apis.md
│       ├── 012-configuration-profiles.md
│       └── 013-cli-first-install.md
│
├── scripts/                             # ── BUILD & CI ──
│   ├── build.sh
│   ├── test.sh
│   ├── lint.sh
│   ├── release.sh
│   ├── generate-openapi.py
│   └── seed-demo.py
│
├── .github/
│   ├── workflows/
│   │   ├── ci.yml
│   │   ├── release.yml
│   │   ├── docker.yml
│   │   └── docs.yml
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   ├── feature_request.md
│   │   └── config.yml
│   ├── PULL_REQUEST_TEMPLATE.md
│   ├── CODEOWNERS
│   └── labels.yml
│
├── .vscode/
│   ├── extensions.json
│   └── settings.json
│
├── .gitignore
├── .pre-commit-config.yaml
├── ruff.toml
├── mypy.ini
├── LICENSE
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── SECURITY.md
├── README.md
└── ROADMAP.md
```

---

## 3. Naming Conventions

### 3.1 Python

| Element | Convention | Example |
|---------|-----------|---------|
| Packages | lowercase, underscores | `symph.modules.storage` |
| Modules | lowercase, underscores | `storage_service.py` |
| Classes | PascalCase | `S3StorageProvider` |
| Functions | snake_case | `get_storage_provider` |
| Variables | snake_case | `storage_provider` |
| Constants | UPPER_CASE | `DEFAULT_CHUNK_SIZE` |
| Private | leading underscore | `_build_connection` |
| Protocols | I prefix | `IStorageProvider` |
| Abstract base | ABC suffix | `StorageProviderABC` |
| Type aliases | PascalCase | `StorageType` |

### 3.2 TypeScript/React Native

| Element | Convention | Example |
|---------|-----------|---------|
| Files | camelCase | `usePlayer.ts`, `trackList.tsx` |
| Components | PascalCase | `TrackList.tsx` |
| Hooks | camelCase + use | `usePlayer` |
| Stores | camelCase | `playerStore` |
| Types | PascalCase | `Track`, `Album` |
| Constants | UPPER_CASE | `DEFAULT_QUALITY` |
| Functions | camelCase | `formatDuration` |

### 3.3 Database

| Element | Convention | Example |
|---------|-----------|---------|
| Tables | snake_case, plural | `media_items`, `track_files` |
| Columns | snake_case | `sort_title`, `play_count` |
| PKs | `id` (UUID v7) | `id` |
| FKs | `{table}_id` | `artist_id` |
| Indexes | `ix_{table}_{column}` | `ix_media_items_title` |
| Constraints | `uq_{table}_{cols}` | `uq_users_email` |

---

## 4. Dependency Graph

```
                     ┌──────────────┐
                     │   apps/mobile │
                     │  SDK only     │
                     └──────┬───────┘
                            │
                     ┌──────▼───────┐
                     │     sdk/      │
                     │  Pure HTTP    │
                     └──────┬───────┘
                            │
         ┌──────────────────┼──────────────────┐
         ▼                  ▼                  ▼
   ┌──────────┐      ┌──────────┐      ┌──────────┐
   │  core/    │      │  cli/    │      │extensions│
   │ No deps  │      │ SDK +    │      │ Plugin   │
   │ outside  │      │ local    │      │ API v1   │
   │ core/    │      │ config   │      │ only     │
   └──────────┘      └──────────┘      └──────────┘
         ▲
         │
   ┌─────┴──────┐
   │  plugins/   │
   │ Plugin API  │
   │ v1 only     │
   └────────────┘
```

### 4.1 Import Rules (enforced by linting)

```
core/modules/     → core/models/  core/database/  core/plugins/api/
core/models/      → core/database/
core/gateway/     → core/modules/  core/plugins/
extensions/*      → core/plugins/api/v1/  sdk/
plugins/*         → core/plugins/api/v1/  sdk/
apps/mobile/      → sdk/  packages/
cli/              → sdk/  (local config only)
sdk/              → nothing (pure HTTP)
```

---

## 5. Removed Compared to v1

| Previously Proposed | Removed Because |
|--------------------|----------------|
| `core/modules/analytics/` | Interface only — implement as extension |
| `core/modules/ai/` | Replaced by intelligence layer interfaces |
| `core/modules/recommendations/` | Interface only — implement as extension |
| `core/modules/notifications/` | Interface only — implement as extension |
| `core/modules/import_export/` | Future v2 feature |
| `core/modules/lyric/` model | Extension-provided |
| `apps/desktop/` full | Skeleton only (future) |
| `workers/` standalone images | Merged into core/Dockerfile |
| `examples/` | Premature — add when v1 stable |
| `tools/` | Merged into scripts/ |
