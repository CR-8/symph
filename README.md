# Symph

**Your media. Your server. Your intelligence.**

Symph is an open-source, self-hosted media platform.  
Stream your music, organize your library, extend with plugins.

---

## Quick Start (Docker — Single Command)

```bash
# Prepare your media directory
mkdir -p ./media
cp ~/Music/* ./media/   # or symlink

# Start Symph
docker compose up -d

# Open your browser
open http://localhost:8000/docs
```

**What you get:**
- Symph server running at `http://localhost:8000`
- API docs at `http://localhost:8000/docs`
- Health check at `http://localhost:8000/api/v1/admin/health`
- Persistent data stored in a Docker volume (`symph_data`)
- Your media mounted from `./media` (or `$SYMPH_MEDIA_PATH`)

**Configuration via environment variables:**
```bash
# Enable auth (default: disabled)
export SYMPH_AUTH__ENABLED=true
export SYMPH_AUTH__JWT_SECRET=your-strong-secret-here
docker compose up -d
```

**Stop:**
```bash
docker compose down
```

**View logs:**
```bash
docker compose logs -f symph
```

---

## Installation (Native)

### Prerequisites

- **Python 3.12+**
- **FFmpeg** (for transcoding support)
- **Optional:** PostgreSQL (for production deployments)

### Install

```bash
# Clone
git clone https://github.com/CR-8/symph.git
cd symph/core

# Install with uv (recommended)
pip install uv
uv sync

# Install with pip
pip install -e ".[dev]"

# Verify
uv run pytest
```

### Configure

Symph uses layered configuration: **env vars → .env file → defaults**.

Key settings you'll want to customize:

| Env Variable | Default | Description |
|---|---|---|
| `SYMPH_SERVER__HOST` | `127.0.0.1` | Bind address (`0.0.0.0` for Docker) |
| `SYMPH_SERVER__PORT` | `8000` | Server port |
| `SYMPH_DATABASE__URL` | `sqlite+aiosqlite:///~/.symph/symph.db` | Database URL |
| `SYMPH_STORAGE__LIBRARY_PATH` | `~/media` | Path to media files |
| `SYMPH_AUTH__ENABLED` | `false` | Enable JWT authentication |
| `SYMPH_AUTH__JWT_SECRET` | `change-me-in-production` | JWT signing secret |
| `SYMPH_STREAMING__FFMPEG_PATH` | `ffmpeg` | FFmpeg binary path |
| `SYMPH_LOGGING__LEVEL` | `info` | Log level |

Create a `.env` file or set environment variables:
```bash
# .env
SYMPH_SERVER__HOST=0.0.0.0
SYMPH_STORAGE__LIBRARY_PATH=/path/to/your/music
```

### Start

```bash
cd core

# Development (auto-reload)
uv run uvicorn symph.api.app:create_app --host 0.0.0.0 --port 8000 --factory --reload

# Production
uv run uvicorn symph.api.app:create_app --host 0.0.0.0 --port 8000 --factory --workers 4
```

---

## API Overview

Once running, explore the full API at `http://localhost:8000/docs`.

| Endpoint | Description |
|---|---|
| `GET /api/v1/admin/health` | Server health check |
| `POST /api/v1/auth/register` | Create account |
| `POST /api/v1/auth/login` | Sign in |
| `GET /api/v1/items` | List media items |
| `GET /api/v1/items/{id}/stream` | Stream with range support |
| `GET /api/v1/items/{id}/download` | Download file |
| `GET /api/v1/albums` | List albums |
| `GET /api/v1/artists` | List artists |
| `GET /api/v1/playlists` | List playlists |
| `GET /api/v1/search/query?q=...` | Full-text search |
| `GET /api/v1/libraries` | List libraries |
| `POST /api/v1/libraries/{id}/scan` | Scan library for new files |
| `WS /api/v1/events` | WebSocket event stream |
| `GET /api/v1/plugins` | List installed plugins |
| `GET /api/v1/storage/info` | Storage tier status |

### Streaming Example

```bash
# Stream an MP3 file with optional transcoding to Opus
curl -H "Range: bytes=0-" \
  "http://localhost:8000/api/v1/items/{id}/stream?format=opus" \
  --output stream.opus
```

### Auth Example

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "me", "email": "me@example.com", "password": "secret123"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username_or_email": "me", "password": "secret123"}'

# Use token
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

---

## CLI

The Symph CLI provides full server management:

```bash
symph init          Interactive setup wizard
symph start         Start the server
symph stop          Stop the server
symph status        Server status
symph doctor        System diagnostics
symph config        Configuration (get/set/list)
symph library       Library management (add/remove/scan)
symph storage       Storage management (list/add/migrate)
symph plugins       Plugin management (install/remove/list/enable/disable)
symph user          User management (create/delete/list)
symph backup        Full backup
symph restore       Restore from backup
symph logs          Tail server logs
```

Install the CLI:
```bash
cd cli
pip install -e .
symph --help
```

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Mobile App                        │
│              (React Native / Expo)                   │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP/WS
┌──────────────────────▼──────────────────────────────┐
│                   API Gateway                        │
│        FastAPI · OpenAPI · WebSocket · SSE           │
├──────────────────────────────────────────────────────┤
│   Auth     │  Streaming  │  Search   │  Plugins      │
│   (JWT)    │  (FFmpeg)   │  (FTS5)   │  (Registry)   │
├────────────┴─────────────┴───────────┴──────────────┤
│                  Service Layer                       │
│   Library · Media · Playback · Storage · Workers     │
├──────────────────────────────────────────────────────┤
│              Database · Storage · Events             │
│   SQLite/PostgreSQL · Tiered FS · Event Bus          │
└──────────────────────────────────────────────────────┘
```

---

## What's Built

### Core Server (Phases 1-9)

| Feature | Status | Details |
|---|---|---|
| Configuration | ✅ | Layered (env → file → defaults), profile-based |
| CLI | ✅ | Full server management with 15+ commands |
| Database | ✅ | SQLite (default) / PostgreSQL, SQLModel ORM, Alembic |
| Media Scanner | ✅ | Recursive scan, MIME detection, tag parsing |
| Tag Parser | ✅ | Audio (Mutagen: ID3, Vorbis, FLAC, MP4), Video (FFprobe), Image (Pillow) |
| Artwork Extraction | ✅ | MP3, FLAC, Vorbis, MP4 cover art |
| Content Hashing | ✅ | BLAKE2b fast hash + SHA-256 full hash |
| File Watcher | ✅ | Real-time filesystem monitoring (watchfiles) |
| Library CRUD | ✅ | Create, list, scan, organize libraries |
| Playlist Management | ✅ | Create, edit, add/remove tracks |
| Favorites & Ratings | ✅ | Toggle favorites, 1-5 star ratings |
| Search | ✅ | Full-text (SQLite FTS5 / PostgreSQL tsvector) + autocomplete |
| Streaming | ✅ | HTTP range requests, FFmpeg transcoding, concurrent limiting |
| Download | ✅ | Direct file download |
| Event Bus | ✅ | Pub/sub with 44 event types, wildcards, WebSocket relay, persistence |
| Workers | ✅ | Abstract task queue, ThreadPool + Celery backends |
| Plugin System | ✅ | Manifest, capability registry, discovery, lifecycle, sandboxing |
| Tiered Storage | ✅ | Local FS, RAM cache, S3, scoring engine, migration scheduler |
| Auth | ✅ | JWT access/refresh, bcrypt, user CRUD, rate limiting, CORS |
| Error Handling | ✅ | Structured errors, validation, global exception handlers |
| Health Checks | ✅ | Server status endpoint |

### Mobile App (Phase 10)

| Feature | Status | Details |
|---|---|---|
| Expo Router | ✅ | File-based tab navigation |
| Design System | ✅ | Dark theme, typography, spacing, colors |
| API Client | ✅ | Auto-refresh tokens, error handling |
| Home Screen | ✅ | Recent albums, recently added tracks |
| Library Screen | ✅ | Browse libraries |
| Search Screen | ✅ | Debounced full-text search |
| Settings Screen | ✅ | Login/register/account management |
| Player Screen | ✅ | Now Playing with play controls |
| Auth Hooks | ✅ | Login, register, logout, token management |
| Player Hooks | ✅ | Queue management, play/pause/seek |

### Test Status

```
307 passed · 1 skipped · Lint clean · Type-check clean · TypeScript compiles
```

---

## Technology Stack

```
Backend:     Python 3.12+ · FastAPI · SQLAlchemy 2.0 · Pydantic v2
Database:    SQLite (default) · PostgreSQL (production)
Workers:     ThreadPool (default) · Celery (production)
Streaming:   FFmpeg · Range requests · On-the-fly transcoding
Storage:     Local FS · RAM cache · S3 · MinIO · R2 · B2
Search:      SQLite FTS5 · PostgreSQL tsvector
Auth:        JWT (access + refresh) · bcrypt · Optional
Frontend:    React Native · Expo · Expo Router
CI/CD:       GitHub Actions · Ruff · Mypy · Pytest
```

---

## Development

```bash
# Setup
cd core
uv sync

# Run tests
uv run pytest

# Lint & type check
uv run ruff check src/ tests/
uv run mypy src/

# Run server in dev mode
uv run uvicorn symph.api.app:create_app --host 0.0.0.0 --port 8000 --factory --reload

# Run CLI in dev mode
cd ../cli
uv run symph --help
```

---

## Repository Structure

```
symph/
├── core/              # Server (ships with every install)
│   ├── src/symph/     # Python package
│   │   ├── api/       # FastAPI routes, middleware, errors
│   │   ├── auth/      # JWT, bcrypt, dependencies
│   │   ├── config/    # Settings, loader, profiles, feature flags
│   │   ├── database/  # SQLModel models, engine, session
│   │   ├── events/    # Event bus, types, persistence
│   │   ├── library/   # Library scanner orchestrator
│   │   ├── media/     # Scanner, parser, hasher, artwork, watcher
│   │   ├── plugins/   # Plugin system (manifest, registry, sandbox)
│   │   ├── schemas/   # Pydantic request/response models
│   │   ├── services/  # Business logic layer
│   │   ├── storage/   # Tiered storage providers, scoring, migration
│   │   ├── streaming/ # Range requests, transcoding
│   │   └── workers/   # Task queue, backends
│   └── tests/         # 307+ tests
├── cli/               # Command-line tool
├── apps/              # Mobile app (React Native / Expo)
├── sdk/               # Python client SDK
├── specs/             # Architecture, ADRs, PRD, roadmap
├── docs/              # Documentation
├── Dockerfile         # Docker build
└── docker-compose.yml # Single-command deployment
```

---

## License

- Core: **AGPL-3.0**
- SDK: **Apache 2.0**
- Mobile App: **MIT**
- Plugins: **Flexible** (author's choice)

---

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) to get started.
