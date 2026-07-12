# ADR-001: Use Python (FastAPI) over Go

**Status:** Accepted

## Context

Symph is a self-hosted media server. The dominant player in this space (Navidrome, 13K+ stars) uses Go. Go offers a single binary, low memory (~30-50MB), fast startup, and excellent concurrency. We need to decide whether to follow the same path or choose Python.

## Alternatives Considered

1. **Go (Navidrome model)**: Single binary, ~30MB RAM, fast startup, excellent concurrency via goroutines, WASM plugin system.
2. **Python (FastAPI)**: Heavier base (~100-150MB with dependencies), but vastly larger AI/ML ecosystem (sentence-transformers, PyTorch, ONNX, NumPy, scikit-learn), rapid development speed, rich plugin ergonomics.
3. **Rust**: Maximum performance, zero-cost abstractions. Steeper learning curve for contributors, smaller ecosystem.
4. **TypeScript (Node.js)**: Fast development, but single-threaded event loop is suboptimal for CPU-intensive tasks like transcoding and AI inference.
5. **C# (.NET)**: Good performance, used by Jellyfin. Smaller AI ecosystem compared to Python.

## Decision

Use **Python 3.12+ with FastAPI** as the primary backend language.

## Tradeoffs

| Pro | Con |
|-----|-----|
| Best AI/ML ecosystem in the industry | Higher memory usage than Go (~150MB vs ~50MB) |
| FastAPI is the fastest Python web framework | Requires Python runtime (no single binary) |
| SQLAlchemy 2.0 + Alembic is the gold standard for DB migrations | Startup time slower than Go (2-3s vs <100ms) |
| uv provides fast, reliable package management | Dependency management inherently more complex than Go |
| Massive community, huge contributor pool | Type system is optional (mitigated by strict mypy) |
| Plugin system via Python modules is ergonomic | No native WASM plugin support |
| Pydantic v2 for validation is excellent | |

## Consequences

- Accept ~150MB idle memory as the baseline for personal deployments
- Use ThreadPool backend as fallback to avoid requiring Redis for async tasks
- Use `uv` for dependency management (fast, reliable, Rust-based)
- Strict mypy enforcement in CI to compensate for Python's optional typing
- CLI will use Typer (Python), requiring Python runtime on the system
- Future: consider compiling CLI with Nuitka or PyInstaller for standalone distribution

## Rejected Options

- **Go**: Rejected because AI/ML ecosystem is immature compared to Python. Building AI features would require either CGo bindings or gRPC calls to a Python sidecar — adding complexity that Python avoids entirely.
- **Rust**: Rejected because it would dramatically reduce the contributor pool. Symph aims for community contribution, and Python has the largest OSS contributor base.
- **TypeScript**: Rejected because CPU-intensive operations (scanning 100K files, transcoding) would block the event loop or require worker threads that add complexity.
