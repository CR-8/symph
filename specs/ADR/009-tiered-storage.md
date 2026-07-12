# ADR-009: Tiered Storage with Intelligent Migration

**Status:** Accepted

## Context

Symph manages personal media libraries that can range from a few gigabytes to multiple terabytes. Users store media on diverse hardware: fast SSDs for active content, large HDDs for bulk storage, NAS for shared access, and cloud storage (S3, B2) for backup and cold archiving.

Most self-hosted media servers support only a single storage location. If the drive fills up, the user must manually move files and update symlinks. There's no concept of "promote frequently-played tracks to SSD, demote untouched tracks to HDD."

## Alternatives Considered

1. **Single storage location** (competitors' model): Simple. Manual management. No automatic migration.
2. **RAID/storage pool (OS-level)**: Not Symph's responsibility. Varies by OS.
3. **Tiered storage with scoring**: Symph manages multiple storage locations. Scoring engine decides where each file lives. Automatic promotion/demotion.
4. **Just-cache model**: SSD is a cache for HDD. Simpler than full tiering. Loses data on cache eviction.

## Decision

Implement **tiered storage** with a scoring engine. Define 6 tiers (RAM → SSD → HDD → NAS → S3 → Cold). Scoring engine evaluates items periodically and generates migration actions (promote/demote).

## Tradeoffs

| Pro | Con |
|-----|-----|
| Hot content stays on fast storage automatically | More complex than single-path storage |
| Cold content migrates to cheap storage automatically | Scoring parameters need tuning per deployment |
| Users can pin content to a tier | Migration traffic consumes bandwidth |
| Storage is a "pool" not a "mount point" | |
| Extensible: new tier providers via plugins | |

## Consequences

- `[storage.tiers]` section in config defines available tiers
- Each tier has a `IStorageProvider` implementation
- Scoring engine runs on a configurable schedule (default: weekly)
- Migration is a task enqueued to the `low` priority queue
- Items pinned to a tier (favorites, recently played) have elevated scores
- Storage CLI commands: `symph storage add/remove/list/migrate`
- Migration progress is published as events (for WebSocket UI)

## Rejected Options

- **Single storage location**: Rejected because it doesn't match real-world hardware diversity. A user with a 512GB laptop SSD and a 4TB external HDD needs both.
- **Just-cache model**: Rejected because cache eviction loses data. Symph should never delete media files automatically. Tiers are authoritative storage locations, not caches.
