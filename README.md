# Symph

**Your media. Your server. Your intelligence.**

Symph is an open-source, self-hosted media platform.  
Stream your music, organize your library, extend with plugins.

> **v1: Music. Core-only. Event-driven. Plugin-ready.**
> Every feature beyond the core is an interface — implemented by extensions or plugins.

---

## Installation

```bash
pipx install symph
symph init
symph doctor
symph start
```

No Docker required. One command to install, one command to start.

[Other installation methods →](docs/getting-started.md)

---

## Why Symph?

| Existing Problem | Symph Solution |
|-----------------|----------------|
| Docker-only install | `pipx`, `uv`, `curl` — CLI-first |
| No mobile app | First-party React Native app |
| No plugin system | Capability-based plugins with stable API |
| No storage abstraction | Tiered: RAM→SSD→HDD→NAS→S3→Cold |
| No AI integration | Intelligence Layer (interfaces + plugins) |
| Designed for one media type | `MediaItem` base — music, podcasts, video, documents |

---

## v1 Scope

### Implemented in Core

```
Gateway     — FastAPI, OpenAPI, WebSocket, SSE
Config      — Profile-based, layered, feature flags
CLI         — Complete command-line tool
Database    — SQLite (default) / PostgreSQL (optional)
Media       — MediaItem scanner, tag parser, artwork
Library     — CRUD, scanning, organization
Streaming   — Range requests, FFmpeg transcoding
Storage     — Tiered: local FS + RAM, scoring engine, migration
Auth        — No-auth (personal) + JWT modes
Search      — Full-text (FTS5 / tsvector)
Events      — Event bus (pub/sub, 40+ event types)
Plugins     — Capability registry, sandbox, lifecycle
Workers     — Abstract TaskQueue + ThreadPool/Celery backends
```

### Interfaces Only (Extensions Provide)

```
Intelligence — Embeddings, Recommendations, Classification, LLMs
Metadata     — MusicBrainz, external metadata enrichment
Analytics    — Listening statistics, heatmaps, Wrapped
Sync         — Cross-device state synchronization
Notifications — Push, webhook, email
```

---

## Quick Start

```bash
# Install
pipx install symph

# Interactive setup
symph init
# → Library path, auth mode, storage config, profile selection

# Check system
symph doctor

# Start server
symph start

# Open mobile app (scan QR code)
```

---

## CLI

```bash
symph init          Interactive setup wizard
symph start         Start the server
symph stop          Stop the server
symph restart       Restart the server
symph status        Server status
symph doctor        System diagnostics
symph config        Configuration (get/set/list)
symph library       Library management (add/remove/scan)
symph storage       Storage management (add/remove/migrate)
symph plugins       Plugin management (install/remove/list)
symph user          User management (create/delete/list)
symph backup        Full backup
symph restore       Restore from backup
symph update        Self-update
symph logs          Tail server logs
```

---

## Technology

```
Backend:     Python 3.12+ • FastAPI • SQLAlchemy 2.0 • Pydantic v2
Frontend:    React Native • Expo • NativeWind • Reanimated
Database:    SQLite (default) • PostgreSQL (production)
Workers:     ThreadPool (default) • Celery (production)
Storage:     Local FS • S3 • MinIO • R2 • B2 • NAS • SMB • NFS
Search:      SQLite FTS5 / PostgreSQL tsvector
Monitoring:  Prometheus • OpenTelemetry (optional)
```

---

## Repository

```
core/        — Ships with every install (no external deps)
extensions/  — Official first-party (separate package)
plugins/     — Third-party community (CLI-installed)
apps/        — Mobile (React Native), Desktop (Tauri — future)
sdk/         — Python client SDK
cli/         — Command-line tool
specs/       — Architecture, ADRs, PRD, roadmap
docs/        — User and developer documentation
```

---

## Development Status

**Phase: Pre-implementation — Architecture Frozen**

| Phase | Focus | Status |
|-------|-------|--------|
| 0 | Repository & Tooling | ✅ Ready |
| 1 | Core Skeleton | ⏳ Awaiting approval |
| 2 | Database & Models | ⏳ |
| 3 | Media Engine | ⏳ |
| 4 | Library & Search | ⏳ |
| 5 | Streaming | ⏳ |
| 6 | Event Bus & Workers | ⏳ |
| 7 | Plugin System | ⏳ |
| 8 | Tiered Storage | ⏳ |
| 9 | Auth & Security | ⏳ |
| 10 | Mobile App MVP | ⏳ |

---

## License

- Core: **AGPL-3.0**
- SDK: **Apache 2.0**
- Extensions: **MIT**
- Plugins: **Flexible** (author's choice)

---

## Community

- [Discussions](https://github.com/symph/symph/discussions)
- [Discord](https://discord.gg/symph)
- [Website](https://symph.sh)

---

## Contributing

We welcome contributions. See [CONTRIBUTING.md](./CONTRIBUTING.md) to get started.
