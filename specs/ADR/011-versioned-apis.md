# ADR-011: Versioned Public APIs with Semantic Versioning

**Status:** Accepted

## Context

Symph exposes multiple APIs: HTTP API for clients, Plugin API for extensions, Event API for event subscribers, SDK API for external developers, and CLI API for automation. Without versioning, any change breaks all consumers. With versioning, consumers opt into the version they support.

## Alternatives Considered

1. **No versioning**: Simple. Breaking changes break consumers unexpectedly.
2. **URL-based versioning** (`/api/v1/`): Clear, cache-friendly. Encourages parallel versions.
3. **Header-based versioning** (`Accept-Version: 1`): Clean URLs. Less visible in logs.
4. **Semver for all APIs**: Every API has a `{major}.{minor}` version. Breaking change = major version bump.

## Decision

Use **URL-based versioning for HTTP API** (`/api/v1/`) + **module-level version constants for all other APIs**. All APIs follow semver conventions.

## Versioned APIs

| API | Location | Version Source |
|-----|----------|---------------|
| HTTP REST | `/api/v1/` | URL prefix |
| WebSocket | `/api/v1/ws/events` | URL prefix |
| Plugin | `core/plugins/api/v1/` | Package path |
| Event | `SymphEvent.type` suffix | `MediaItemAddedV1` |
| CLI | `symph --api-version 1` | CLI argument |
| SDK | `pip install symph-sdk==1.*` | Package version |

## Tradeoffs

| Pro | Con |
|-----|-----|
| Consumers explicitly opt into versions | Multiple versions to maintain |
| Breaking changes are visible and communicated | URL versioning can lead to duplication |
| Plugin API version protects extension ecosystem | |
| Deprecation window is documented and predictable | |

## Deprecation Policy

1. Mark endpoint as deprecated in OpenAPI spec + response header `X-API-Deprecated: true`
2. Log warning in server metrics (count of deprecated endpoint usage)
3. Keep deprecated endpoint for 2 minor releases (e.g., v1.x → v1.x+2)
4. Remove in the next major release (v2.0)

## Consequences

- Core Plugin API v1 is frozen once v1.0 ships. No breaking changes until v2.0.
- Extensions declare `api_version` in manifest. Core rejects incompatible extensions.
- New API versions are additive (v1 → v1.1 adds endpoints, v2 breaks compatibility)
- OpenAPI spec is versioned and published with each release
- SDK version pins to API major version

## Rejected Options

- **No versioning**: Rejected because Symph aims for hundreds of contributors and third-party plugins. Breaking changes without versioning would destroy community trust.
- **Header-based versioning**: Rejected because URL-based versioning is more visible in logs, metrics, and documentation. A developer looking at `GET /api/v1/items` immediately knows the API version.
