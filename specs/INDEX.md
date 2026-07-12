# Symph — Specifications Index

**Last updated:** 2026-07-12 (v2 revision)

## Design Specifications

| Document | Description | Status |
|----------|-------------|--------|
| [`PRD.md`](./PRD.md) | Product Requirements — vision, v1 scope (core-only), feature flags, success metrics | v2 (Revised) |
| [`ARCHITECTURE.md`](./ARCHITECTURE.md) | System architecture — event-driven, MediaItem, intelligence layer, tiered storage, feature flags, worker abstraction, capability plugins | v2 (Revised) |
| [`REPOSITORY.md`](./REPOSITORY.md) | Repository structure — core/extensions/plugins split, naming conventions, dependency graph, import rules | v2 (Revised) |
| [`TECHNICAL-DESIGN.md`](./TECHNICAL-DESIGN.md) | Technical deep-dive — plugin capabilities, tiered storage, MediaItem scanner, worker abstraction, intelligence interfaces, sync engine | v2 (Revised) |
| [`ROADMAP.md`](./ROADMAP.md) | Implementation roadmap — 10 phases, 26 weeks, release cadence | v2 (Revised) |

## Architecture Decision Records

| ADR | Title | Status |
|-----|-------|--------|
| [ADR-001](./ADR/001-use-python-fastapi.md) | Use Python (FastAPI) over Go | Accepted |
| [ADR-002](./ADR/002-use-react-native-expo.md) | Use React Native (Expo) over Flutter or Web PWA | Accepted |
| [ADR-003](./ADR/003-core-extensions-plugins.md) | Split into Core, Extensions, Plugins | Accepted |
| [ADR-004](./ADR/004-event-driven-architecture.md) | Event-driven architecture with central Event Bus | Accepted |
| [ADR-005](./ADR/005-media-item-base-entity.md) | MediaItem polymorphic base entity | Accepted |
| [ADR-006](./ADR/006-intelligence-layer-interfaces.md) | Intelligence Layer — interfaces only in core | Accepted |
| [ADR-007](./ADR/007-worker-abstraction.md) | Abstract worker backend (not tied to Celery) | Accepted |
| [ADR-008](./ADR/008-feature-flags.md) | Feature flag system | Accepted |
| [ADR-009](./ADR/009-tiered-storage.md) | Tiered storage with intelligent migration | Accepted |
| [ADR-010](./ADR/010-plugin-capability-system.md) | Capability-based plugin system | Accepted |
| [ADR-011](./ADR/011-versioned-apis.md) | Versioned public APIs with semantic versioning | Accepted |
| [ADR-012](./ADR/012-configuration-profiles.md) | Configuration profiles | Accepted |
| [ADR-013](./ADR/013-cli-first-install.md) | CLI-first installation (pipx/uv over Docker) | Accepted |

## Key Architectural Changes — v1 → v2

| Area | v1 (Original) | v2 (Revised) |
|------|--------------|--------------|
| Modules | 18 modules, all in core | 10 core modules (implemented) + 6 interface-only modules |
| Repository | `core/` monolithic | `core/` + `extensions/` + `plugins/` three-tier |
| AI | Concrete AI module (implemented) | Intelligence Layer (interfaces only) |
| Events | Mentioned, not central | Event Bus is the central nervous system |
| Data Model | Music-specific (Track, Album, Artist) | MediaItem base (Track extends it) |
| Workers | Celery-specific | ITaskQueue abstraction, ThreadPool + Celery |
| Storage | Single tier | RAM → SSD → HDD → NAS → S3 → Cold |
| Feature Flags | Not present | Flag enum, runtime-checkable |
| Plugin System | Generic hooks | Capability-based registration |
| APIs | Single HTTP API | Versioned HTTP + Plugin + Event + SDK APIs |
| Configuration | Simple env/file layering | Profile-based (personal/prod/enterprise) |
| ADRs | Not present | 13 ADRs with context, alternatives, tradeoffs |
