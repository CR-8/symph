# Symph — Product Requirements Document

**Status:** Draft v2 (Revised — Core-Only v1 Scope)
**Theme:** Modern, open-source, self-hosted, AI-capable media platform
**Tagline:** Your media. Your server. Your intelligence.

---

## 1. Product Vision

Symph is a self-hosted media platform for managing, streaming, organizing, and intelligently interacting with personal media libraries. Built from day one as a **capability-based plugin platform** with an event-driven core.

Version 1 ships only **Gateway, Configuration, CLI, Database, Media Engine, Library, Streaming, and Storage**. Every other feature exists as interfaces, protocols, and extension points — ready for plugins without core changes.

---

## 2. Why Symph Exists

| Gap | How Symph Solves It |
|-----|-------------------|
| No first-party mobile app | React Native Expo app ships with v1 |
| Docker-only installation | `pipx`/`uv`/curl install, CLI-first |
| No CLI for management | `symph init/start/doctor/plugin/storage/...` |
| No storage abstraction | Tiered storage: RAM→SSD→HDD→NAS→S3→Cold |
| No plugin architecture | Capability-based: plugins register what they provide |
| Poor auth options | No-auth (personal) + JWT modes |
| Designed around one media type | `MediaItem` base entity, music is one subclass |
| No AI integration path | Intelligence Layer: interfaces for everything AI |

---

## 3. v1 Scope — What We Implement

### 3.1 Core (Implemented)

```
Gateway     — FastAPI server, middleware, OpenAPI, WebSocket, SSE
Config      — Profile-based layered configuration, feature flags
CLI         — Complete command-line tool (Typer)
Database    — SQLite default, PostgreSQL optional, Alembic migrations
Media Engine — MediaItem scanner, tag parser, hashing, artwork
Library     — CRUD, scanning orchestration, organization
Streaming   — HTTP range requests, transcoding (FFmpeg)
Storage     — Local FS + RAM cache, tiered abstraction, scoring, migration
Auth        — No-auth mode + JWT mode
Search      — Basic full-text (SQLite FTS5 / PostgreSQL tsvector)
Events      — Event bus (pub/sub), 40+ typed event types
Plugins     — Capability registry, sandbox, lifecycle manager
Workers     — Abstract TaskQueue, ThreadPool + Celery backends
```

### 3.2 Interfaces Only (Not Implemented in Core)

```
Intelligence Layer — IEmbeddingProvider, IRecommendationProvider,
                     IClassificationProvider, ILLMProvider,
                     IFeatureExtractionProvider, IAgentProvider
Metadata API       — IMetadataProvider
Analytics API      — IAnalyticsProvider
Sync API           — ISyncProvider
Notification API   — INotifier
```

### 3.3 Extensions (Shipped Separately, v1)

```
storage-s3              — S3/MinIO/R2/B2 provider
metadata-musicbrainz    — MusicBrainz metadata enrichment
ai-embeddings-local     — sentence-transformers via ONNX
scrobbler-lastfm        — Last.fm scrobbling
lyrics-provider         — Lyrics display
```

### 3.4 Explicitly Out of v1 Scope

```
Semantic search         — Requires AI embedding extension
AI playlists            — Requires LLM provider plugin
Recommendations         — Requires recommendation provider plugin
Wrapped / Year-in-review — Requires analytics extension
Plugin marketplace      — Requires registry + web UI
Desktop app             — Tauri (future)
Sync engine             — Architecture only
Downloader              — Requires storage policy + analytics
CarPlay / Android Auto  — Future
Video streaming         — Future
Podcasts                — Future
Documents / Images      — Future
```

---

## 4. Target Users (v1)

| Persona | Scale | Auth | Storage |
|---------|-------|------|---------|
| Solo listener | 1 user, 10K-100K tracks | None | Local SSD |
| Family | 2-10 users | JWT | Local + NAS |
| Enthusiast | 1-5 users, 500K+ tracks | JWT | SSD + HDD + S3 |
| Homelabber | 1-50 users | JWT/OIDC | Tiered |

---

## 5. Feature Flag Defaults (v1)

```toml
[features]
# Core (always on)
auth = true
search_fulltext = true

# Gated (off by default in v1)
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
```

---

## 6. Non-Functional Requirements

| Metric | Target |
|--------|--------|
| Library scan (50K tracks) | < 2 minutes |
| API response (p95) | < 50ms cached |
| Time to first byte (stream) | < 200ms |
| Memory (idle, personal mode) | < 200MB |
| Concurrent streams | 10+ per GB RAM |
| Max library size | 1M+ items |
| Database migrations | Always backward-compatible |
| Plugin API stability | Semantic versioning, 2-minor deprecation window |

---

## 7. Success Metrics (v1)

- **GitHub stars:** 500+ within 3 months
- **Contributors:** 20+ external within 6 months
- **PyPI downloads:** 5K+ within 3 months
- **Extensions published:** 5+ first-party, 3+ third-party within 6 months
- **Issues closed:** 90%+ within 30 days
- **Documentation:** 100% of public API documented
- **Test coverage:** 80%+ line coverage on core modules
