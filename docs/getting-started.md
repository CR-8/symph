# Getting Started

## Installation

### Recommended (pipx)

```bash
pipx install symph
```

### Alternative (uv)

```bash
uv tool install symph
```

### One-liner (curl)

```bash
curl -fsSL https://symph.sh/install | sh
```

### Docker

```bash
docker run -v ./data:/data -p 8000:8000 symph/server
```

## Initialize

```bash
symph init
```

The interactive wizard will guide you through:

- Library path (where your media files are stored)
- Storage configuration (local, S3, NAS)
- Authentication mode (none, JWT)
- Database (SQLite default, PostgreSQL for production)
- Profile selection (personal, production, enterprise)

## Verify

```bash
symph doctor
```

Checks Python version, FFmpeg availability, database connectivity, disk space,
storage provider configuration, and plugin compatibility.

## Start

```bash
symph start
```

The server starts on `http://localhost:8000`.  
OpenAPI documentation is available at `http://localhost:8000/docs`.

## Next Steps

- [Full CLI Reference](./cli/index.md)
- [API Documentation](./api/index.md)
- [Plugin Development Guide](./plugins/development.md)
