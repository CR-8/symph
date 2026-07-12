# Symph — Implementation Roadmap

**Status:** Draft v2 (Revised — Core-Only v1)

---

## Phase 0: Repository & Tooling (Week 1)

**Goal:** Repository ready for contributors. CI green. Code standards enforced.

| Task | Est. |
|------|------|
| Initialize monorepo structure (core/, cli/, apps/, sdk/, extensions/) | S |
| Configure uv + pyproject.toml (core, cli, sdk) | S |
| Configure Ruff, mypy, pre-commit hooks | S |
| Set up GitHub Actions CI (test, lint, typecheck on PR) | M |
| Create Dockerfile (server + worker in one image) | S |
| Write CONTRIBUTING.md, CODE_OF_CONDUCT.md, SECURITY.md | S |
| Configure issue/PR templates, CODEOWNERS, labels | S |
| **Total** | **S: 5, M: 1** |

---

## Phase 1: Core Skeleton (Week 2-3)

**Goal:** Bootable server with config, health endpoint, CLI skeleton.

| Task | Est. |
|------|------|
| Configuration loader (layered: env → file → profile → defaults) | M |
| Profile system (personal, development, testing, production, enterprise) | M |
| Feature flag service | S |
| Database engine factory (SQLite async / PostgreSQL async) | M |
| Base model (declarative base, UUID mixin, timestamp mixin) | S |
| FastAPI application factory with middleware | M |
| Health endpoint (`/api/v1/admin/health`) | S |
| OpenAPI auto-documentation | S |
| Error handling framework (SymphError hierarchy) | S |
| CLI skeleton (`symph init`, `symph start`, `symph doctor`) | M |
| CLI `symph config get/set` | S |
| **Total** | **S: 6, M: 5** |

---

## Phase 2: Database & Models (Week 4-5)

**Goal:** All ORM models, first migration, Alembic setup.

| Task | Est. |
|------|------|
| MediaItem base model (polymorphic) | M |
| Track model (extends MediaItem) | S |
| Artist model | S |
| Album model | S |
| Genre model | S |
| Library model | S |
| Playlist + PlaylistItem models | S |
| User model | S |
| Favorite model (polymorphic) | S |
| Rating model (polymorphic) | S |
| PlaybackHistory model | S |
| Artwork model (polymorphic) | S |
| MediaFile model | S |
| Plugin persistence model | S |
| Alembic setup + first migration | M |
| **Total** | **S: 12, M: 2** |

---

## Phase 3: Media Engine (Week 6-8)

**Goal:** Library scanning works. Media files parsed. Artwork extracted.

| Task | Est. |
|------|------|
| Media file scanner (recursive walk, MIME detection) | L |
| Audio tag parser (Mutagen: ID3, Vorbis, FLAC, MP4) | L |
| Video parser (FFmpeg probe: duration, codec, resolution) | M |
| Image parser (Pillow: dimensions, EXIF) | M |
| Content hasher (xxhash3 fast + SHA-256 full) | M |
| Artwork extractor + cache | M |
| Filesystem watcher (watchfiles) | M |
| Scanner orchestration (full scan, incremental scan) | M |
| Multi-library support | M |
| Event publishing: scan progress, item added/updated/removed | M |
| **Total** | **S: 0, M: 7, L: 2** |

---

## Phase 4: Library & Organization (Week 9-10)

**Goal:** Browsing, playlists, favorites, ratings, search.

| Task | Est. |
|------|------|
| Library CRUD routes | M |
| MediaItem listing with pagination, filtering, sorting | M |
| Artist + Album + Track CRUD routes | M |
| Playlist CRUD with items | M |
| Favorites toggle + listing | S |
| Ratings (1-5 stars) | S |
| Playback history recording | M |
| Full-text search (SQLite FTS5 + PostgreSQL tsvector) | M |
| Search autocomplete | S |
| Search route (`/api/v1/search/query`) | M |
| **Total** | **S: 3, M: 6, L: 0** |

---

## Phase 5: Streaming (Week 11-12)

**Goal:** Audio streams with range requests, transcoding.

| Task | Est. |
|------|------|
| HTTP range request parsing | M |
| Direct file streaming (no transcoding) | M |
| Transcoding with FFmpeg (FLAC → MP3/Opus) | L |
| Transcoding cache management | M |
| Stream route (`/api/v1/items/{id}/stream`) | M |
| Download route (`/api/v1/items/{id}/download`) | S |
| Concurrent stream limiting | S |
| **Total** | **S: 2, M: 4, L: 1** |

---

## Phase 6: Event Bus & Workers (Week 13-14)

**Goal:** Event-driven architecture operational. Workers abstracted.

| Task | Est. |
|------|------|
| Event bus implementation (in-memory pub/sub) | M |
| 40+ typed event definitions | M |
| WebSocket event relay (server → client) | M |
| Event persistence (optional, for late-joining subscribers) | M |
| TaskQueue interface + Task model | M |
| ThreadPool backend | M |
| Celery backend (optional dependency) | M |
| Worker configuration + task routing | M |
| **Total** | **S: 0, M: 8** |

---

## Phase 7: Plugin System (Week 15-16)

**Goal:** Plugins installable, capability-registerable, sandboxed.

| Task | Est. |
|------|------|
| Plugin manifest model + validation | M |
| Plugin discovery (filesystem scanning) | M |
| Plugin capability registry | M |
| Plugin lifecycle (install, enable, disable, remove) | L |
| Plugin API v1 package (`core/plugins/api/v1/`) | M |
| Plugin sandbox (subprocess with resource limits) | L |
| Plugin config UI routes | M |
| Plugin CLI commands (`symph plugin install/remove/list`) | M |
| **Total** | **S: 0, M: 5, L: 2** |

---

## Phase 8: Tiered Storage (Week 17-18)

**Goal:** Storage abstraction, local + S3 providers, tier migration.

| Task | Est. |
|------|------|
| IStorageProvider interface + StorageTier model | M |
| Local filesystem provider (SSD + HDD tiers) | M |
| In-memory cache provider (RAM tier) | M |
| Tier router (read from best tier, write to primary) | L |
| Scoring engine (recency × frequency × importance) | M |
| Tier migration scheduler (promote/demote rules) | L |
| Storage CLI commands (`symph storage add/list/migrate`) | M |
| Storage admin routes | M |
| **Total** | **S: 0, M: 5, L: 2** |

---

## Phase 9: Auth & Security (Week 19-20)

**Goal:** Authentication working in all modes.

| Task | Est. |
|------|------|
| No-auth mode (personal deployment) | S |
| JWT auth with refresh tokens | M |
| Password hashing (bcrypt) | M |
| User CRUD routes | M |
| Auth middleware (optional per-mode) | M |
| Rate limiting middleware | M |
| CORS middleware | S |
| User CLI commands (`symph user create/delete/list`) | M |
| **Total** | **S: 2, M: 6** |

---

## Phase 10: Mobile App MVP (Week 21-26)

**Goal:** First mobile build — browse, play, search.

| Task | Est. |
|------|------|
| Expo project setup + Expo Router | M |
| Design system (theme, typography, spacing, dark/AMOLED mode) | M |
| API client (TanStack Query + generated types) | M |
| Home screen (recently played, new additions) | L |
| Library browser (albums, artists, playlists) | L |
| Now Playing screen | XL |
| Audio player (react-native-track-player) | XL |
| Queue management | L |
| Search screen | M |
| Settings screen | M |
| Offline download support (basic) | L |
| Tablet-optimized layouts | M |
| **Total** | **S: 0, M: 6, L: 4, XL: 2** |

---

## Complexity Scale

| Level | Days | Description |
|-------|------|-------------|
| S | 1-2 | Single file, well-understood |
| M | 3-5 | Multiple files, clear spec |
| L | 6-10 | Multiple modules, some unknowns |
| XL | 11-20 | Cross-cutting, new territory |

**Total estimated effort: ~26 weeks (6.5 months)**

---

## Release Cadence

```
v0.1.0   Week 3   — Core skeleton, config, health, CLI skeleton
v0.2.0   Week 5   — All DB models, Alembic migrations
v0.3.0   Week 8   — Media scanning, tag parsing, artwork
v0.4.0   Week 10  — Library browsing, playlists, search
v0.5.0   Week 12  — Streaming with transcoding
v0.6.0   Week 14  — Event bus, workers operational
v0.7.0   Week 16  — Plugin system operational
v0.8.0   Week 18  — Tiered storage, S3 provider
v0.9.0   Week 20  — Auth all modes, security hardened
v0.10.0  Week 26  — Mobile app MVP
v1.0.0   Week 26  — Public release (mobile + core)
```

---

## Post-v1

```
v1.1     — S3 extension, MusicBrainz metadata extension
v1.2     — AI embeddings extension, semantic search
v1.3     — Recommendations extension
v1.4     — Sync engine, multi-device state
v1.5     — Desktop app (Tauri)
v1.6     — Plugin marketplace, webhooks
v2.0     — Podcasts + Audiobooks support
```
