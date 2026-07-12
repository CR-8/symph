# ADR-003: Split Repository into Core, Extensions, and Plugins

**Status:** Accepted

## Context

The initial architecture co-located all modules inside the `core/` package. This created a monolithic feel, unclear boundaries between what ships with the product vs. what is optional, and no separation between first-party and third-party code.

## Alternatives Considered

1. **All-in-core**: Everything in one package. Simple dependency management. No versioning issues. Hard to distinguish "core platform" from "optional add-on."
2. **Core + plugins only**: Two tiers. Workable but conflates official extensions with community plugins.
3. **Core + Extensions + Plugins (three tiers)**: Clear responsibility boundary at each level.

## Decision

Use a **three-tier layout**:

```
core/        — Ships with every install. Minimal. Zero external runtime deps beyond Python stdlib + FastAPI + SQLAlchemy.
extensions/  — Official first-party. Shipped separately (pip install symph-ext-* or CLI-managed).
plugins/     — Third-party community. Installed via `symph plugin install <name>`.
```

## Tradeoffs

| Pro | Con |
|-----|-----|
| Core remains small and auditable | Three-tier requires clear documentation on where things belong |
| Extensions version independently of core | Dependency resolution can be complex (extension requires core >=X.Y) |
| Third-party plugins cannot masquerade as official | More CI jobs (test core, test extensions, compatibility matrix) |
| Clear licensing boundary (AGPL core, MIT extensions, flexible plugins) | |

## Consequences

- `core/` must never import from `extensions/` or `plugins/`
- `extensions/` and `plugins/` may only import from `core/plugins/api/v1/` (the stable Plugin API)
- Extensions declared in `SymphExtension` registry (not in core)
- Plugin API v1 is the contract between core and all plugins/extensions
- Core CI runs on every PR. Extension CI runs on extension changes only

## Rejected Options

- **All-in-core**: Rejected because it conflates "Symph the platform" with "Symph the product." A user who wants only music streaming shouldn't need to install AI embedding models.
- **Core + plugins**: Rejected because it lacks a home for official but optional features (S3 storage, MusicBrainz metadata). Bundling S3 in core adds unnecessary deps; making it a "plugin" makes it seem third-party.
