# ADR-008: Feature Flag System

**Status:** Accepted

## Context

Symph will ship features at different maturity levels. Core features (media scanning, streaming, library) must always be available. Experimental features (semantic search, AI playlists, Wrapped) should be opt-in. Some features may never be available on certain hardware (AI on Raspberry Pi).

Without a feature flag system, users would need to edit complex configuration files, set environment variables, or compile custom builds to enable/disable features.

## Alternatives Considered

1. **No feature flags**: All features always available. Simple. Forces users to install dependencies they may not want. Potential for confusion when features don't work on low-end hardware.
2. **Compile-time flags (environment variables)**: `SYMPH_ENABLE_AI=true`. Works but requires restart. No runtime control.
3. **Feature flag service**: Runtime-checkable flags. Can be toggled via API or config. Supports conditional behavior in both API and worker code.
4. **Plugin-based gating**: Unavailable features simply have no registered plugin. Clean but doesn't help with core features that are implemented but experimental.

## Decision

Implement a **Feature Flag Service** that checks flags at runtime. Flags are defined in an enum, configured in `[features]` config section, overrideable via environment variables and API.

## Tradeoffs

| Pro | Con |
|-----|-----|
| Runtime toggle without restart | Code complexity of checking flags everywhere |
| Per-environment configuration (dev enables all, prod enables stable only) | Testing matrix grows (flags × configurations) |
| Workers check flags before executing gated tasks | Feature flag tech debt if flags are never removed |
| Zero-dependency implementation (pure Python) | |

## Consequences

- Flags are defined in `FeatureFlag` enum
- `FeatureFlagService.is_enabled(flag)` is the canonical check
- API endpoints return 404 when gated behind a disabled flag
- Worker tasks check flag before execution (skip if disabled)
- Flags can be toggled at runtime via `POST /api/v1/admin/features`
- Environment variable `SYMPH_FEATURE_*` overrides config file
- Unused flags are deprecated and removed after 2 releases
- Documentation lists all flags and their defaults

## Rejected Options

- **No feature flags**: Rejected because v1 ships experimental features (search_fuzzy) alongside core features. Without flags, users may encounter half-baked features.
- **Compile-time flags**: Rejected because users should not need to restart the server to enable a feature.
