# ADR-005: MediaItem Polymorphic Base Entity

**Status:** Accepted

## Context

Symph v1 focuses on music. However, the architecture must support podcasts, audiobooks, video, documents, and images in the future. If we design models around music concepts (Track, Album, Artist, Genre), adding new media types later will require either inheritance hacks or a complete refactor.

## Alternatives Considered

1. **Music-first models** (Track, Album, Artist, Genre): Simple for v1. Painful to extend later. Adding podcasts = new model with similar fields.
2. **MediaItem base with single-table inheritance**: Single table, polymorphic identity column. Subclasses add type-specific fields.
3. **MediaItem base with joined-table inheritance**: Separate tables per subclass. More normalized. More joins.
4. **Fully generic (JSON blob)**: Everything stored as JSON. Flexible but loses type safety and query performance.
5. **No base — independent models per media type**: Clean separation. Duplicate code for common fields.

## Decision

Use **single-table inheritance** with a `MediaItem` base class. `Track`, `PodcastEpisode`, `VideoItem`, `Document`, and `ImageItem` inherit from it.

## Tradeoffs

| Pro | Con |
|-----|-----|
| Single query for all media types | Some columns will be NULL for specific types |
| Simple to add new media types (extend, not modify) | Table can grow wide with many subtypes |
| Polymorphic queries work out of the box | Type-specific constraints require application-level enforcement |
| SQLAlchemy's `__mapper_args__` makes this ergonomic | |
| All media uses the same routing (stream, download, favorite) | |

## Consequences

- Core ships only `MediaItem` + `Track` subclass (music v1)
- Podcast, video, document, image models ship as extensions
- The `/api/v1/items` route is media-type-agnostic
- Type-specific routes (`/api/v1/artists`, `/api/v1/albums`) are optional extensions
- MediaType is an enum: `music.track`, `music.album`, `music.artist`, `podcast.episode`, `video`, `document`, `image`
- `metadata` column is a JSON field for type-specific data not covered by columns

## Rejected Options

- **Music-first models**: Rejected because it would require renaming Track to MediaItem in v2, breaking the API. Contributors would need to understand "why is this called Track when it handles video?"
- **JSON blob storage**: Rejected because we lose type safety, query performance, and foreign key relationships. SQLite and Postgres both handle polymorphic tables well.
- **Joined-table inheritance**: Rejected for v1 because the join overhead is unnecessary when most queries target a single media type. Can be adopted later if performance warrants.
