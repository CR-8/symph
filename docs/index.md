# Symph Documentation

Symph is a self-hosted, AI-powered media platform.  
Stream your music, organize your library, extend with plugins.

## Quick Links

- [Getting Started](./getting-started.md)
- [Architecture](./architecture.md)
- [CLI Reference](./cli/index.md)
- [API Reference](./api/index.md)
- [Plugin Development](./plugins/development.md)
- [Contributing](./contributing.md)
- [Roadmap](./roadmap.md)

## Core Principles

- **CLI-first**: Install with `pipx install symph`, configure with `symph init`
- **Event-driven**: Modules communicate through events, never direct calls
- **Plugin-based**: Everything is extensible through typed capabilities
- **Storage-abstracted**: Local, NAS, S3, R2, B2 — interchangeable
- **Media-agnostic**: `MediaItem` base class supports any media type
