# API Reference

The Symph HTTP API follows RESTful conventions with OpenAPI documentation.

## Base URL

```
http://localhost:8000/api/v1
```

## Versioning

All endpoints are versioned via URL prefix (`/api/v1/`).  
Breaking changes require a new major version. Deprecated endpoints include
the `X-API-Deprecated: true` response header.

## Core Endpoints

### Items

```
GET    /api/v1/items              # List media items
GET    /api/v1/items/{id}         # Get item details
GET    /api/v1/items/{id}/stream  # Stream media file
GET    /api/v1/items/{id}/download # Download media file
POST   /api/v1/items/{id}/favorite # Toggle favorite
PUT    /api/v1/items/{id}/rating  # Set rating
```

### Library

```
GET    /api/v1/library            # List libraries
POST   /api/v1/library            # Add library
GET    /api/v1/library/{id}       # Library details
DELETE /api/v1/library/{id}       # Remove library
POST   /api/v1/library/{id}/scan  # Trigger scan
```

### Playlists

```
GET    /api/v1/playlists
POST   /api/v1/playlists
GET    /api/v1/playlists/{id}
PUT    /api/v1/playlists/{id}
DELETE /api/v1/playlists/{id}
POST   /api/v1/playlists/{id}/items
DELETE /api/v1/playlists/{id}/items/{item_id}
```

### Search

```
GET    /api/v1/search/query       # Full-text search
GET    /api/v1/search/autocomplete
```

### Playback

```
POST   /api/v1/playback/start
POST   /api/v1/playback/stop
POST   /api/v1/playback/progress
```

### Admin

```
GET    /api/v1/admin/health
GET    /api/v1/admin/info
```

## Authentication

See `Authentication` section in the Architecture specification.

## Events (WebSocket)

Connect to `/api/v1/ws/events` for real-time server events.

## Full Specification

Interactive API documentation is available at `/docs` when the server is running.
